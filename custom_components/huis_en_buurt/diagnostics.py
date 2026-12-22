"""Diagnostics for Home & Neighbourhood NL.

The address, its BAG ids, the coordinates and the neighbourhood are redacted:
together they identify where the user lives.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant

from .const import (
    CONF_ADDRESS_ID,
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_OBJECT_ID,
)
from .coordinator import HuisEnBuurtConfigEntry

TO_REDACT = {
    CONF_ADDRESS_ID,
    CONF_OBJECT_ID,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_GAS_ENTITY,
    CONF_ELECTRICITY_ENTITY,
    "title",
    "unique_id",
    "pand_id",
    "own",
    "reference",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: HuisEnBuurtConfigEntry
) -> dict[str, Any]:
    """Return redacted diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = asdict(coordinator.data) if coordinator.data else None
    if data is not None:
        data["fetched"] = data["fetched"].isoformat()
        # Exact building figures (build year, floor area, roof) together can
        # single out a house, so only report which parts are present.
        data["building"] = sorted(
            k for k, v in (data["building"] or {}).items() if v is not None
        )
        data["roof"] = sorted(
            k for k, v in (data["roof"] or {}).items() if v is not None
        )
        # Neighbourhood figures could be looked up at CBS to find the
        # neighbourhood; keep only which figures exist and from which year.
        hood = data["neighbourhood"] or {}
        data["neighbourhood"] = {
            "edition": hood.get("edition"),
            "value_years": {
                key: item.get("year")
                for key, item in (hood.get("values") or {}).items()
            },
            "municipality_year": (hood.get("municipality") or {}).get("year"),
        }
        # Restrictions (with distances and monument numbers) and the soil
        # name/code could point to the parcel: keep counts and the group.
        restrictions = data["restrictions"]
        if restrictions is not None:
            data["restrictions"] = {
                "count": restrictions.get("count"),
                "at_address": len(restrictions.get("at_address") or []),
                "groups": restrictions.get("groups"),
                "truncated": restrictions.get("truncated"),
            }
        if data["soil"] is not None:
            data["soil"] = {"group": data["soil"].get("group")}
    return {
        "entry": async_redact_data(
            {
                "title": entry.title,
                "unique_id": entry.unique_id,
                "data": dict(entry.data),
                "options": dict(entry.options),
            },
            TO_REDACT,
        ),
        "last_update_success": coordinator.last_update_success,
        "data": async_redact_data(data, TO_REDACT) if data is not None else None,
    }
