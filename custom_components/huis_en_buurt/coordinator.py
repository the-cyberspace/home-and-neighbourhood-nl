"""Data update coordinator for Home & Neighbourhood NL."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    EventStateChangedData,
    HomeAssistant,
    callback,
)
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import HuisEnBuurtClient, PdokError
from .const import (
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_HOUSE_TYPE,
    CONF_OBJECT_ID,
    CONF_USE_3DBAG,
    DOMAIN,
    HOUSE_TYPE_NONE,
    REMOTE_REFRESH,
    RESTRICTIONS_REFRESH,
    RETRY_AFTER_FAILURE,
    SOIL_REFRESH,
    STORAGE_VERSION,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

# Comparison needs (almost) a full year of statistics.
MIN_DAYS = 330
COMPARE_KINDS: dict[str, str] = {
    "gas": CONF_GAS_ENTITY,
    "electricity": CONF_ELECTRICITY_ENTITY,
}
STAT_UNITS = {"volume": "m³", "energy": "kWh"}
EXTRAS_KEYS = ("restrictions", "restrictions_fetched", "soil", "soil_fetched")

type HuisEnBuurtConfigEntry = ConfigEntry[HuisEnBuurtCoordinator]


@dataclass(slots=True)
class HuisEnBuurtData:
    """Everything the entities show."""

    building: dict[str, Any] | None
    roof: dict[str, Any] | None
    neighbourhood: dict[str, Any] | None
    fetched: datetime
    restrictions: dict[str, Any] | None = None
    soil: dict[str, Any] | None = None
    comparison: dict[str, dict[str, Any]] = field(default_factory=dict)


class HuisEnBuurtCoordinator(DataUpdateCoordinator[HuisEnBuurtData]):
    """Fetch open data rarely; compare own consumption daily (locally)."""

    config_entry: HuisEnBuurtConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: HuisEnBuurtConfigEntry,
        client: HuisEnBuurtClient,
        latitude: float,
        longitude: float,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        self._lat = latitude
        self._lon = longitude
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._remote: dict[str, Any] | None = None
        self._last_attempt: datetime | None = None
        self._extras_attempt: dict[str, datetime] = {}
        self._failing = False
        # Meters that had no state yet: one listener each, plus one for "started".
        self._waiting: dict[str, CALLBACK_TYPE] = {}
        self._started_unsub: CALLBACK_TYPE | None = None
        entry.async_on_unload(self._async_stop_waiting)

    async def _async_setup(self) -> None:
        """Load the cached open data, so a restart does not download again."""
        self._remote = await self._store.async_load()

    def _remote_is_stale(self) -> bool:
        remote = self._remote
        if not remote:
            return True
        if remote.get(CONF_OBJECT_ID) != self.config_entry.data[CONF_OBJECT_ID]:
            return True
        if remote.get(CONF_USE_3DBAG) != self.config_entry.options.get(
            CONF_USE_3DBAG, True
        ):
            return True
        fetched = dt_util.parse_datetime(str(remote.get("fetched", "")))
        return fetched is None or dt_util.utcnow() - fetched > REMOTE_REFRESH

    async def _async_fetch_remote(self) -> dict[str, Any]:
        entry = self.config_entry
        use_3dbag = entry.options.get(CONF_USE_3DBAG, True)
        building = await self.client.async_get_building(
            entry.data[CONF_OBJECT_ID], self._lat, self._lon
        )
        roof = None
        if use_3dbag and building and building.get("pand_id"):
            roof = await self.client.async_get_roof(building["pand_id"])
        neighbourhood = await self.client.async_get_neighbourhood(
            self._lat, self._lon, dt_util.now().year
        )
        return {
            CONF_OBJECT_ID: entry.data[CONF_OBJECT_ID],
            CONF_USE_3DBAG: use_3dbag,
            "fetched": dt_util.utcnow().isoformat(),
            "building": building,
            "roof": roof,
            "neighbourhood": neighbourhood,
        }

    async def _async_update_data(self) -> HuisEnBuurtData:
        now = dt_util.utcnow()
        retry_ok = (
            self._last_attempt is None
            or now - self._last_attempt >= RETRY_AFTER_FAILURE
            or not self._remote
        )
        if self._remote_is_stale() and retry_ok:
            self._last_attempt = now
            try:
                remote = await self._async_fetch_remote()
            except PdokError as err:
                if not self._remote or (
                    self._remote.get(CONF_OBJECT_ID)
                    != self.config_entry.data[CONF_OBJECT_ID]
                ):
                    raise UpdateFailed(
                        translation_domain=DOMAIN,
                        translation_key="cannot_connect",
                        translation_placeholders={"error": str(err)},
                    ) from err
                if not self._failing:
                    _LOGGER.info(
                        "Open data could not be refreshed (%s); keeping the "
                        "cached data and retrying later",
                        err,
                    )
                    self._failing = True
            else:
                if self._failing:
                    _LOGGER.info("Open data refreshed again")
                    self._failing = False
                previous = self._remote or {}
                if previous.get(CONF_OBJECT_ID) == remote[CONF_OBJECT_ID]:
                    # Restrictions and soil have their own refresh rhythm.
                    for key in EXTRAS_KEYS:
                        if key in previous:
                            remote.setdefault(key, previous[key])
                self._remote = remote
                await self._store.async_save(remote)

        await self._async_refresh_extras(now)

        remote = self._remote or {}
        fetched = dt_util.parse_datetime(str(remote.get("fetched", ""))) or now
        data = HuisEnBuurtData(
            building=remote.get("building"),
            roof=remote.get("roof"),
            neighbourhood=remote.get("neighbourhood"),
            fetched=fetched,
            restrictions=remote.get("restrictions"),
            soil=remote.get("soil"),
        )
        data.comparison = await self._async_comparison(data)
        return data

    async def _async_refresh_extras(self, now: datetime) -> None:
        """Refresh restrictions (weekly) and soil (monthly) on their own.

        A failure here never fails the update: the previous values are kept
        and the next try comes after RETRY_AFTER_FAILURE.
        """
        remote = self._remote
        if not remote or (
            remote.get(CONF_OBJECT_ID) != self.config_entry.data[CONF_OBJECT_ID]
        ):
            return
        changed = False
        for key, max_age in (
            ("restrictions", RESTRICTIONS_REFRESH),
            ("soil", SOIL_REFRESH),
        ):
            fetched = dt_util.parse_datetime(str(remote.get(f"{key}_fetched", "")))
            if fetched is not None and now - fetched <= max_age:
                continue
            attempt = self._extras_attempt.get(key)
            if attempt is not None and now - attempt < RETRY_AFTER_FAILURE:
                continue
            self._extras_attempt[key] = now
            value: dict[str, Any] | None
            try:
                if key == "restrictions":
                    value = await self.client.async_get_restrictions(
                        self._lat, self._lon
                    )
                else:
                    value = await self.client.async_get_soil(self._lat, self._lon)
            except PdokError as err:
                _LOGGER.info("Could not refresh %s (%s); retrying later", key, err)
                continue
            remote[key] = value
            remote[f"{key}_fetched"] = now.isoformat()
            changed = True
        if changed:
            await self._store.async_save(remote)

    # ----- comparison with own consumption (local only) -------------------- #
    def _issue_id(self, kind: str) -> str:
        return f"missing_{kind}_entity_{self.config_entry.entry_id}"

    def _entity_is_gone(self, entity_id: str) -> bool:
        """Only a started Home Assistant can tell that a meter really is gone.

        While Home Assistant starts, integrations are still adding their
        entities, so a missing state means nothing yet. After the start an
        entity without a state that is also not in the entity registry (or is
        disabled there) will not come back by itself.
        """
        if self.hass.state is not CoreState.running:
            return False
        registry_entry = er.async_get(self.hass).async_get(entity_id)
        return registry_entry is None or registry_entry.disabled

    async def _async_comparison(
        self, data: HuisEnBuurtData
    ) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        options = self.config_entry.options
        for kind, option in COMPARE_KINDS.items():
            entity_id = options.get(option)
            if not entity_id:
                ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(kind))
                continue
            if self.hass.states.get(entity_id) is None:
                self._async_wait_for(entity_id)
                if not self._entity_is_gone(entity_id):
                    ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(kind))
                    out[kind] = {"reason": "entity_not_ready"}
                    continue
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    self._issue_id(kind),
                    is_fixable=False,
                    severity=ir.IssueSeverity.WARNING,
                    translation_key="missing_entity",
                    translation_placeholders={"entity_id": entity_id},
                )
                out[kind] = {"reason": "entity_missing"}
                continue
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(kind))
            out[kind] = await self._async_compare(kind, entity_id, data)
        return out

    @callback
    def _async_wait_for(self, entity_id: str) -> None:
        """Recompute the comparison once the meter has a state or HA started."""
        if entity_id not in self._waiting:

            @callback
            def _state_changed(event: Event[EventStateChangedData]) -> None:
                if event.data["new_state"] is not None:
                    self._async_schedule_recompute()

            self._waiting[entity_id] = async_track_state_change_event(
                self.hass, entity_id, _state_changed
            )
        if self._started_unsub is None and self.hass.state is not CoreState.running:
            self._started_unsub = async_at_started(self.hass, self._async_started)

    @callback
    def _async_started(self, _hass: HomeAssistant) -> None:
        self._started_unsub = None
        self._async_schedule_recompute()

    @callback
    def _async_stop_waiting(self) -> None:
        for unsub in self._waiting.values():
            unsub()
        self._waiting.clear()
        if self._started_unsub is not None:
            self._started_unsub()
            self._started_unsub = None

    @callback
    def _async_schedule_recompute(self) -> None:
        self.config_entry.async_create_task(
            self.hass, self._async_recompute(), f"{DOMAIN} comparison"
        )

    async def _async_recompute(self) -> None:
        """Redo only the local comparison with the cached open data.

        No request goes out: the building and neighbourhood figures come from
        the data the coordinator already has.
        """
        if self.data is None:
            return
        self._async_stop_waiting()
        comparison = await self._async_comparison(self.data)
        if comparison != self.data.comparison:
            self.data = replace(self.data, comparison=comparison)
            self.async_update_listeners()

    async def _async_compare(
        self, kind: str, entity_id: str, data: HuisEnBuurtData
    ) -> dict[str, Any]:
        values = (data.neighbourhood or {}).get("values") or {}
        house_type = self.config_entry.options.get(CONF_HOUSE_TYPE, HOUSE_TYPE_NONE)
        ref = None
        ref_kind = "neighbourhood"
        if house_type != HOUSE_TYPE_NONE:
            ref = values.get(f"{kind}_{house_type}")
            ref_kind = "neighbourhood_house_type"
        if ref is None:
            ref = values.get(kind)
            ref_kind = "neighbourhood"
        usage = await async_own_usage(self.hass, entity_id)
        result: dict[str, Any] = {
            "reference_kind": ref_kind,
            "reference": ref["value"] if ref else None,
            "reference_year": ref["year"] if ref else None,
        }
        if usage is None:
            return {**result, "reason": "no_statistics"}
        own, days = usage
        result.update(own=round(own), days=days)
        if days < MIN_DAYS:
            return {**result, "reason": "not_enough_history"}
        if not ref or not ref["value"]:
            return {**result, "reason": "no_reference"}
        result["ratio"] = round(100 * own / ref["value"])
        return result


async def async_own_usage(
    hass: HomeAssistant, entity_id: str
) -> tuple[float, int] | None:
    """Consumption over the last 365 full days, from long-term statistics.

    Runs entirely inside Home Assistant (recorder); nothing is sent anywhere.
    Returns (total, days covered) or None without statistics.
    """
    if "recorder" not in hass.config.components:
        return None
    # Imported here so the integration still loads without the recorder.
    from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
        statistics_during_period,
    )
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    end = dt_util.start_of_local_day()
    start = end - timedelta(days=365)
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        start,
        end,
        {entity_id},
        "day",
        STAT_UNITS,
        {"change"},
    )
    rows = stats.get(entity_id) or []
    if not rows:
        return None
    total = sum(float(row.get("change") or 0) for row in rows)
    first = dt_util.utc_from_timestamp(float(rows[0]["start"]))
    days = max(0, round((end - first).total_seconds() / 86400))
    return total, days
