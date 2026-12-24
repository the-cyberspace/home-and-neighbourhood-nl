"""Sensor tests (values from the Gouda demo fixtures)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from homeassistant.const import (
    ATTR_ATTRIBUTION,
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_HOMEASSISTANT_STARTED,
)
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.util import slugify
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import (
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_HOUSE_TYPE,
    DOMAIN,
)
from custom_components.huis_en_buurt.entity import KEY_OBJECT_IDS

from .conftest import SOIL_URL, WKPB_URL, load, register_open_data

pytestmark = pytest.mark.freeze_time("2026-12-13 12:00:00+00:00")
USAGE = "custom_components.huis_en_buurt.coordinator.async_own_usage"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    if hass.config_entries.async_get_entry(entry.entry_id) is None:
        entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_home_and_neighbourhood_sensors(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """All default sensors carry the right values, units and attribution."""
    await _setup(hass, mock_config_entry)

    expected = {
        "sensor.gouda_home_build_year": "1459",
        "sensor.gouda_home_floor_area": "1311",
        "sensor.gouda_home_intended_use": "mixed",
        "sensor.gouda_home_ridge_height": "21.9",
        "sensor.gouda_home_roof_area": "823.7",
        "sensor.gouda_neighbourhood_name": "Nieuwe Markt e.o.",
        "sensor.gouda_neighbourhood_average_gas_use_per_home": "660",
        "sensor.gouda_neighbourhood_average_electricity_use_per_home": "1920",
        "sensor.gouda_neighbourhood_residents": "1460",
        "sensor.gouda_neighbourhood_homes": "957",
        "sensor.gouda_neighbourhood_average_home_value_woz": "279000",
        "sensor.gouda_neighbourhood_homes_with_solar_panels": "5",
        "sensor.gouda_neighbourhood_gas_free_homes": "6",
    }
    for entity_id, value in expected.items():
        state = hass.states.get(entity_id)
        assert state is not None, entity_id
        assert state.state == value, entity_id

    gas = hass.states.get("sensor.gouda_neighbourhood_average_gas_use_per_home")
    assert gas.attributes[ATTR_UNIT_OF_MEASUREMENT] == "m³"
    assert gas.attributes["year"] == 2024
    assert gas.attributes["municipality_average"] == 730
    assert gas.attributes["terraced_average"] == 990
    assert gas.attributes["terraced_year"] == 2023
    assert gas.attributes["detached_average"] is None
    assert "CBS" in gas.attributes[ATTR_ATTRIBUTION]
    assert "PDOK" in gas.attributes[ATTR_ATTRIBUTION]
    ridge = hass.states.get("sensor.gouda_home_ridge_height")
    assert ridge.attributes["method"] == "ridge"
    assert "3DBAG" in ridge.attributes[ATTR_ATTRIBUTION]
    hood = hass.states.get("sensor.gouda_neighbourhood_name")
    assert hood.attributes["municipality"] == "Gouda"

    # Less common sensors are disabled by default.
    for entity_id in (
        "sensor.gouda_home_median_roof_height",
        "sensor.gouda_neighbourhood_households",
        "sensor.gouda_neighbourhood_population_density",
    ):
        entry = entity_registry.async_get(entity_id)
        assert (
            entry is not None
            and entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        )

    fetched = entity_registry.async_get("sensor.gouda_neighbourhood_open_data_fetched")
    assert fetched.entity_category is not None

    devices = dr.async_entries_for_config_entry(
        device_registry, mock_config_entry.entry_id
    )
    assert {d.entry_type for d in devices} == {dr.DeviceEntryType.SERVICE}
    assert len(devices) == 3
    assert all(
        (DOMAIN, f"{mock_config_entry.entry_id}_{key}") in d.identifiers
        for d, key in zip(
            sorted(devices, key=lambda d: d.name or ""),
            ("home", "neighbourhood", "parcel"),
            strict=True,
        )
    )


async def test_house_type_and_comparison(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """House type sensors and the local comparison."""
    hass.states.async_set("sensor.gas_meter", "1000", {"unit_of_measurement": "m³"})
    hass.states.async_set("sensor.grid_import", "5000", {"unit_of_measurement": "kWh"})
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={
            CONF_HOUSE_TYPE: "terraced",
            CONF_GAS_ENTITY: "sensor.gas_meter",
            CONF_ELECTRICITY_ENTITY: "sensor.grid_import",
        },
    )

    async def usage(hass: HomeAssistant, entity_id: str) -> tuple[float, int] | None:
        return {"sensor.gas_meter": (792.4, 365), "sensor.grid_import": (1000.0, 120)}[
            entity_id
        ]

    with patch(USAGE, side_effect=usage):
        await _setup(hass, mock_config_entry)

    assert (
        hass.states.get(
            "sensor.gouda_neighbourhood_average_gas_use_for_my_house_type"
        ).state
        == "990"
    )
    assert (
        hass.states.get(
            "sensor.gouda_neighbourhood_average_electricity_use_for_my_house_type"
        ).state
        == "2160"
    )
    gas = hass.states.get("sensor.gouda_home_gas_use_compared_to_neighbourhood")
    assert gas.state == "80"  # 792 / 990
    assert gas.attributes["reference"] == "neighbourhood_house_type"
    assert gas.attributes["reference_year"] == 2023
    assert gas.attributes["own_usage"] == 792
    elec = hass.states.get(
        "sensor.gouda_home_electricity_use_compared_to_neighbourhood"
    )
    assert elec.state == "unknown"
    assert elec.attributes["reason"] == "not_enough_history"
    assert len(issue_registry.issues) == 0


@pytest.mark.parametrize(
    ("house_type", "usage", "state", "reason", "reference"),
    [
        ("detached", (1320.0, 365), "200", None, "neighbourhood"),  # secret → buurt
        ("none", None, "unknown", "no_statistics", "neighbourhood"),
    ],
)
async def test_comparison_fallbacks(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    house_type: str,
    usage: tuple[float, int] | None,
    state: str,
    reason: str | None,
    reference: str,
) -> None:
    """Secret house-type figures fall back to the neighbourhood average."""
    hass.states.async_set("sensor.gas_meter", "1")
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={CONF_HOUSE_TYPE: house_type, CONF_GAS_ENTITY: "sensor.gas_meter"},
    )
    with patch(USAGE, return_value=usage):
        await _setup(hass, mock_config_entry)
    gas = hass.states.get("sensor.gouda_home_gas_use_compared_to_neighbourhood")
    assert gas.state == state
    assert gas.attributes["reason"] == reason
    assert gas.attributes["reference"] == reference


async def test_missing_meter_creates_repair_issue(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """A removed meter raises a repair issue; it goes away when fixed."""
    mock_config_entry.add_to_hass(hass)
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={CONF_GAS_ENTITY: "sensor.removed_meter"}
    )
    await _setup(hass, mock_config_entry)
    issue_id = f"missing_gas_entity_{mock_config_entry.entry_id}"
    assert issue_registry.async_get_issue(DOMAIN, issue_id)
    gas = hass.states.get("sensor.gouda_home_gas_use_compared_to_neighbourhood")
    assert gas.attributes["reason"] == "entity_missing"

    hass.states.async_set("sensor.removed_meter", "1")
    with patch(USAGE, return_value=(500.0, 365)):
        await mock_config_entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None
    assert (
        hass.states.get("sensor.gouda_home_gas_use_compared_to_neighbourhood").state
        == "76"
    )

    # Removing the entry also clears issues.
    hass.states.async_remove("sensor.removed_meter")
    await mock_config_entry.runtime_data.async_refresh()
    assert issue_registry.async_get_issue(DOMAIN, issue_id)
    assert await hass.config_entries.async_remove(mock_config_entry.entry_id)
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


GAS = "sensor.gouda_home_gas_use_compared_to_neighbourhood"


async def test_startup_meter_not_loaded_yet(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
) -> None:
    """While HA starts, a meter without a state is not a repair issue.

    The comparison is redone (from the cached open data, without requests)
    as soon as the meter gets its state.
    """
    hass.set_state(CoreState.starting)
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={
            CONF_GAS_ENTITY: "sensor.gas_meter",
            CONF_ELECTRICITY_ENTITY: "sensor.grid_import",
        },
    )
    await _setup(hass, mock_config_entry)
    assert len(issue_registry.issues) == 0
    assert hass.states.get(GAS).attributes["reason"] == "entity_not_ready"
    calls = open_data.call_count

    with patch(USAGE, return_value=(500.0, 365)):
        hass.states.async_set("sensor.gas_meter", "1000")
        await hass.async_block_till_done()
    gas = hass.states.get(GAS)
    assert gas.state == "76"  # 500 / 660
    assert gas.attributes["reason"] is None
    elec = hass.states.get(
        "sensor.gouda_home_electricity_use_compared_to_neighbourhood"
    )
    assert elec.attributes["reason"] == "entity_not_ready"
    assert len(issue_registry.issues) == 0
    assert open_data.call_count == calls

    # Started, and the electricity meter is still nowhere: now it is an issue.
    with patch(USAGE, return_value=(500.0, 365)):
        hass.set_state(CoreState.running)
        hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
        await hass.async_block_till_done()
    issue_id = f"missing_electricity_entity_{mock_config_entry.entry_id}"
    assert issue_registry.async_get_issue(DOMAIN, issue_id)
    assert set(issue_registry.issues) == {(DOMAIN, issue_id)}
    elec = hass.states.get(
        "sensor.gouda_home_electricity_use_compared_to_neighbourhood"
    )
    assert elec.attributes["reason"] == "entity_missing"
    assert hass.states.get(GAS).state == "76"
    assert open_data.call_count == calls


async def test_registered_meter_without_state_later_appears(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """A registered meter whose integration has not loaded yet: wait for it."""
    entity_registry.async_get_or_create(
        "sensor", "p1_monitor", "gas", suggested_object_id="gas_meter"
    )
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={CONF_GAS_ENTITY: "sensor.gas_meter"}
    )
    await _setup(hass, mock_config_entry)
    assert len(issue_registry.issues) == 0
    assert hass.states.get(GAS).attributes["reason"] == "entity_not_ready"
    calls = open_data.call_count

    with patch(USAGE, return_value=(990.0, 365)):
        hass.states.async_set("sensor.gas_meter", "1000")
        await hass.async_block_till_done()
    assert hass.states.get(GAS).state == "150"
    assert len(issue_registry.issues) == 0
    assert open_data.call_count == calls


async def test_meter_really_gone_and_disabled(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    issue_registry: ir.IssueRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """After the start, an unknown or disabled meter is a repair issue.

    It clears by itself when the meter comes back.
    """
    entity_registry.async_get_or_create(
        "sensor",
        "p1_monitor",
        "power",
        suggested_object_id="grid_import",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        options={
            CONF_GAS_ENTITY: "sensor.removed_meter",
            CONF_ELECTRICITY_ENTITY: "sensor.grid_import",
        },
    )
    await _setup(hass, mock_config_entry)
    entry_id = mock_config_entry.entry_id
    assert set(issue_registry.issues) == {
        (DOMAIN, f"missing_gas_entity_{entry_id}"),
        (DOMAIN, f"missing_electricity_entity_{entry_id}"),
    }
    assert hass.states.get(GAS).attributes["reason"] == "entity_missing"

    with patch(USAGE, return_value=(500.0, 365)):
        hass.states.async_set("sensor.removed_meter", "1")
        await hass.async_block_till_done()
    assert set(issue_registry.issues) == {
        (DOMAIN, f"missing_electricity_entity_{entry_id}"),
    }
    assert hass.states.get(GAS).state == "76"


async def test_unload_while_waiting_for_start(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Unloading during the start removes the pending listeners."""
    hass.set_state(CoreState.starting)
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={CONF_GAS_ENTITY: "sensor.gas_meter"}
    )
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    assert coordinator._waiting
    assert coordinator._started_unsub is not None
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert not coordinator._waiting
    assert coordinator._started_unsub is None
    hass.set_state(CoreState.running)


async def test_recompute_before_first_data(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A recompute without data yet does nothing."""
    mock_config_entry.add_to_hass(hass)
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    coordinator.data = None
    await coordinator._async_recompute()
    assert coordinator.data is None


async def test_device_names_follow_entry_title(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """All devices carry the entry title, so entity IDs are unique per entry."""
    await _setup(hass, mock_config_entry)
    names = sorted(
        d.name or ""
        for d in dr.async_entries_for_config_entry(
            device_registry, mock_config_entry.entry_id
        )
    )
    assert names == ["Gouda home", "Gouda neighbourhood", "Gouda plot"]
    # Short entity name on the neighbourhood device: no "Neighbourhood
    # Neighbourhood name" any more.
    hood = hass.states.get("sensor.gouda_neighbourhood_name")
    assert hood.attributes["friendly_name"] == "Gouda neighbourhood Name"


async def test_existing_entity_ids_are_kept(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """An update keeps the entity IDs of existing installations.

    The unique IDs did not change, so the entity registry keeps the entity IDs
    that were made by 0.1.x (sensor.home_*, sensor.neighbourhood_*).
    """
    mock_config_entry.add_to_hass(hass)
    entry_id = mock_config_entry.entry_id
    for key, object_id in (
        ("build_year", "home_build_year"),
        ("intended_use", "home_intended_use"),
        ("neighbourhood", "neighbourhood_neighbourhood_name"),
    ):
        entity_registry.async_get_or_create(
            "sensor",
            DOMAIN,
            f"{entry_id}_{key}",
            suggested_object_id=object_id,
            config_entry=mock_config_entry,
        )
    await _setup(hass, mock_config_entry)

    assert hass.states.get("sensor.home_build_year").state == "1459"
    assert hass.states.get("sensor.home_intended_use").state == "mixed"
    assert (
        hass.states.get("sensor.neighbourhood_neighbourhood_name").state
        == "Nieuwe Markt e.o."
    )
    assert hass.states.get("sensor.gouda_home_build_year") is None
    assert hass.states.get("sensor.gouda_neighbourhood_name") is None


@pytest.mark.parametrize(
    ("codes", "state", "uses"),
    [
        ("woonfunctie", "residential", ["residential"]),
        ("Winkelfunctie", "retail", ["retail"]),
        ("woonfunctie, kantoorfunctie", "mixed", ["residential", "office"]),
        ("overige gebruiksfunctie", "other", ["other"]),
        ("onbekende functie", "unknown", []),
        (None, "unknown", []),
    ],
)
async def test_intended_use_enum(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    codes: str | None,
    state: str,
    uses: list[str],
) -> None:
    """BAG codes become readable, translatable enum states."""
    await _setup(hass, mock_config_entry)
    coordinator = mock_config_entry.runtime_data
    coordinator.data.building["intended_use"] = codes
    coordinator.async_update_listeners()
    await hass.async_block_till_done()

    use = hass.states.get("sensor.gouda_home_intended_use")
    assert use.state == state
    assert use.attributes["device_class"] == "enum"
    assert "mixed" in use.attributes["options"]
    assert "residential" in use.attributes["options"]
    assert use.attributes["uses"] == uses
    assert use.attributes["bag_codes"] == codes


async def test_parcel_sensors(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Public-law restrictions (WKPB) and the soil type (BRO soil map)."""
    await _setup(hass, mock_config_entry)

    # The old town hall is a national monument: one restriction on the parcel.
    at = hass.states.get("sensor.gouda_plot_public_restrictions_on_the_parcel")
    assert at.state == "1"
    assert "publiekrechtelijke beperkingen" in at.attributes[ATTR_ATTRIBUTION]
    first = at.attributes["restrictions"][0]
    assert first["group"] == "Erfgoedwet"
    assert first["distance"] == 0
    assert first["monument_number"]
    assert "id" not in first

    near = hass.states.get("sensor.gouda_plot_public_restrictions_nearby")
    assert near.state == "12"
    assert near.attributes["radius"] == 250
    assert near.attributes["by_group"] == {"Erfgoedwet": 8, "Gemeentewet": 4}
    assert len(near.attributes["nearest"]) == 10
    distances = [x["distance"] for x in near.attributes["nearest"]]
    assert distances == sorted(distances)
    assert near.attributes["incomplete"] is False

    soil = hass.states.get("sensor.gouda_plot_soil_type")
    assert soil.state == "sand"
    assert soil.attributes["options"] == ["sand", "clay", "peat", "loam", "other"]
    assert soil.attributes["soil_name"] == "Duinvaaggronden"
    assert soil.attributes["texture"] == "leemarm en zwak lemig fijn zand"
    assert soil.attributes["soil_code"] == "Zd21"
    assert "BRO" in soil.attributes[ATTR_ATTRIBUTION]


async def test_parcel_sensors_without_data(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Built-up areas have no soil map; failing restrictions stay unknown."""
    aioclient_mock.get(SOIL_URL, json=load("soil_demo.json"))
    for coll in ("pb_multipolygon", "pb_multilinestring"):
        aioclient_mock.get(WKPB_URL.format(collection=coll), status=503)
    register_open_data(aioclient_mock)
    await _setup(hass, mock_config_entry)
    assert hass.states.get("sensor.gouda_plot_soil_type").state == "unknown"
    assert (
        hass.states.get("sensor.gouda_plot_public_restrictions_on_the_parcel").state
        == "unknown"
    )
    assert hass.states.get("sensor.gouda_plot_public_restrictions_nearby").state == (
        "unknown"
    )
    # The main data is not affected.
    assert hass.states.get("sensor.gouda_home_build_year").state == "1459"


async def test_entity_ids_are_english_in_other_languages(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """A Dutch installation gets English entity IDs and Dutch names."""
    hass.config.language = "nl"
    await _setup(hass, mock_config_entry)

    ids = sorted(
        e.entity_id
        for e in er.async_entries_for_config_entry(
            entity_registry, mock_config_entry.entry_id
        )
    )
    assert "sensor.gouda_home_build_year" in ids
    assert "sensor.gouda_neighbourhood_name" in ids
    assert "sensor.gouda_plot_soil_type" in ids
    assert not [i for i in ids if "woning" in i or "buurt" in i or "perceel" in i]
    state = hass.states.get("sensor.gouda_home_build_year")
    assert state is not None
    assert state.attributes["friendly_name"] != "Gouda home Build year"


async def test_upgrade_in_dutch_keeps_old_ids_and_adds_english_ones(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """0.3.0 -> 0.3.1 in a Dutch installation.

    Entities that 0.3.0 registered with a Dutch entity ID keep it; an entity
    that did not exist yet gets an English entity ID.
    """
    hass.config.language = "nl"
    mock_config_entry.add_to_hass(hass)
    entry_id = mock_config_entry.entry_id
    entity_registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry_id}_build_year",
        suggested_object_id="gouda_woning_bouwjaar",
        config_entry=mock_config_entry,
    )
    await _setup(hass, mock_config_entry)

    assert hass.states.get("sensor.gouda_woning_bouwjaar").state == "1459"
    assert hass.states.get("sensor.gouda_home_build_year") is None
    assert hass.states.get("sensor.gouda_home_intended_use") is not None


def test_key_object_ids_follow_english_names() -> None:
    """The suggested entity IDs match the English entity names."""
    names = json.loads(
        (
            Path(__file__).parent.parent
            / "custom_components/huis_en_buurt/translations/en.json"
        ).read_text(encoding="utf-8")
    )["entity"]["sensor"]
    assert {
        key: slugify(value["name"]) for key, value in names.items()
    } == KEY_OBJECT_IDS
