"""Sensors for Home & Neighbourhood NL."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfArea,
    UnitOfEnergy,
    UnitOfLength,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import ELECTRICITY_BY_TYPE, GAS_BY_TYPE
from .const import (
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_HOUSE_TYPE,
    CONF_USE_3DBAG,
    HOUSE_TYPE_NONE,
)
from .coordinator import HuisEnBuurtConfigEntry, HuisEnBuurtCoordinator, HuisEnBuurtData
from .entity import HuisEnBuurtEntity

# Only one coordinator does the work; entities never poll themselves.
PARALLEL_UPDATES = 0

ATTR_OPEN_DATA = "Bron: CBS, Kadaster/PDOK"
ATTR_BAG = "Bron: Kadaster/PDOK (BAG)"
ATTR_CBS = "Bron: CBS, Kadaster/PDOK (CBS Wijken en Buurten, CC BY 4.0)"
ATTR_3DBAG = "© 3DBAG by tudelft3d and 3DGI (CC BY 4.0); Bron: Kadaster/PDOK (BAG)"
ATTR_WKPB = "Bron: Kadaster/PDOK (Wkpb, publiekrechtelijke beperkingen, CC BY 4.0)"
ATTR_SOIL = "Bron: BRO Bodemkaart (TNO/WUR) via PDOK"
SOIL_OPTIONS: list[str] = ["sand", "clay", "peat", "loam", "other"]
ATTR_COMPARE = "Bron: CBS (buurtgemiddelde); eigen verbruik uit Home Assistant"


@dataclass(frozen=True, kw_only=True)
class HuisEnBuurtSensorDescription(SensorEntityDescription):
    """Describes a Home & Neighbourhood sensor."""

    device: str
    value_fn: Callable[[HuisEnBuurtData], Any]
    attrs_fn: Callable[[HuisEnBuurtData], dict[str, Any]] | None = None
    attribution: str = ATTR_OPEN_DATA


def _b(data: HuisEnBuurtData, key: str) -> Any:
    return (data.building or {}).get(key)


def _r(data: HuisEnBuurtData, key: str) -> Any:
    return (data.roof or {}).get(key)


def _nv(data: HuisEnBuurtData, key: str) -> dict[str, Any]:
    return ((data.neighbourhood or {}).get("values") or {}).get(key) or {}


def _n(data: HuisEnBuurtData, key: str) -> Any:
    return _nv(data, key).get("value")


def _year_attr(key: str) -> Callable[[HuisEnBuurtData], dict[str, Any]]:
    return lambda data: {"year": _nv(data, key).get("year")}


# BAG "gebruiksdoel" codes (Kadaster, Catalogus BAG 2018) mapped to the
# option keys of the intended use enum sensor.
INTENDED_USES: dict[str, str] = {
    "woonfunctie": "residential",
    "bijeenkomstfunctie": "assembly",
    "celfunctie": "detention",
    "gezondheidszorgfunctie": "healthcare",
    "industriefunctie": "industrial",
    "kantoorfunctie": "office",
    "logiesfunctie": "lodging",
    "onderwijsfunctie": "education",
    "sportfunctie": "sport",
    "winkelfunctie": "retail",
    "overige gebruiksfunctie": "other",
}
INTENDED_USE_MIXED = "mixed"
INTENDED_USE_OPTIONS: list[str] = [*INTENDED_USES.values(), INTENDED_USE_MIXED]


def _intended_uses(data: HuisEnBuurtData) -> list[str]:
    """All intended uses of the address as option keys, in BAG order."""
    raw = _b(data, "intended_use") or ""
    keys: list[str] = []
    for code in str(raw).split(","):
        key = INTENDED_USES.get(code.strip().lower())
        if key and key not in keys:
            keys.append(key)
    return keys


def _intended_use(data: HuisEnBuurtData) -> str | None:
    """One use gives that use; more than one gives "mixed"."""
    keys = _intended_uses(data)
    if not keys:
        return None
    return keys[0] if len(keys) == 1 else INTENDED_USE_MIXED


def _home_value(data: HuisEnBuurtData) -> int | None:
    # CBS publishes the average WOZ value in thousands of euros.
    val = _n(data, "home_value")
    return None if val is None else round(val * 1000)


def _energy_attrs(kind: str) -> Callable[[HuisEnBuurtData], dict[str, Any]]:
    types = GAS_BY_TYPE if kind == "gas" else ELECTRICITY_BY_TYPE

    def attrs(data: HuisEnBuurtData) -> dict[str, Any]:
        muni = (data.neighbourhood or {}).get("municipality") or {}
        out: dict[str, Any] = {
            "year": _nv(data, kind).get("year"),
            "municipality_average": muni.get(kind),
            "municipality_year": muni.get("year"),
        }
        if kind == "electricity":
            out["return_average"] = _n(data, "electricity_return")
        for house_type in types:
            item = _nv(data, f"{kind}_{house_type}")
            out[f"{house_type}_average"] = item.get("value")
            out[f"{house_type}_year"] = item.get("year")
        return out

    return attrs


HOME_SENSORS: tuple[HuisEnBuurtSensorDescription, ...] = (
    HuisEnBuurtSensorDescription(
        key="build_year",
        translation_key="build_year",
        device="home",
        attribution=ATTR_BAG,
        value_fn=lambda d: _b(d, "build_year"),
        attrs_fn=lambda d: {
            "status": _b(d, "pand_status"),
            "buildings": _b(d, "pand_count"),
            "units_in_building": _b(d, "units_in_pand"),
        },
    ),
    HuisEnBuurtSensorDescription(
        key="floor_area",
        translation_key="floor_area",
        device="home",
        attribution=ATTR_BAG,
        device_class=SensorDeviceClass.AREA,
        native_unit_of_measurement=UnitOfArea.SQUARE_METERS,
        suggested_display_precision=0,
        value_fn=lambda d: _b(d, "floor_area"),
        attrs_fn=lambda d: {"status": _b(d, "object_status")},
    ),
    HuisEnBuurtSensorDescription(
        key="intended_use",
        translation_key="intended_use",
        device="home",
        attribution=ATTR_BAG,
        device_class=SensorDeviceClass.ENUM,
        options=INTENDED_USE_OPTIONS,
        value_fn=_intended_use,
        attrs_fn=lambda d: {
            "uses": _intended_uses(d),
            "bag_codes": _b(d, "intended_use"),
        },
    ),
)

ROOF_SENSORS: tuple[HuisEnBuurtSensorDescription, ...] = (
    HuisEnBuurtSensorDescription(
        key="ridge_height",
        translation_key="ridge_height",
        device="home",
        attribution=ATTR_3DBAG,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=1,
        value_fn=lambda d: _r(d, "ridge_height"),
        attrs_fn=lambda d: {
            "method": _r(d, "ridge_source"),
            "roof_type": _r(d, "roof_type"),
            "floors": _r(d, "floors"),
            "point_cloud": _r(d, "point_cloud"),
            "point_cloud_year": _r(d, "point_cloud_year"),
        },
    ),
    HuisEnBuurtSensorDescription(
        key="roof_height_median",
        translation_key="roof_height_median",
        device="home",
        attribution=ATTR_3DBAG,
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _r(d, "roof_height_median"),
    ),
    HuisEnBuurtSensorDescription(
        key="roof_area",
        translation_key="roof_area",
        device="home",
        attribution=ATTR_3DBAG,
        device_class=SensorDeviceClass.AREA,
        native_unit_of_measurement=UnitOfArea.SQUARE_METERS,
        suggested_display_precision=0,
        value_fn=lambda d: _r(d, "roof_area"),
        attrs_fn=lambda d: {
            "flat": _r(d, "roof_area_flat"),
            "slanted": _r(d, "roof_area_slanted"),
        },
    ),
)

NEIGHBOURHOOD_SENSORS: tuple[HuisEnBuurtSensorDescription, ...] = (
    HuisEnBuurtSensorDescription(
        key="neighbourhood",
        translation_key="neighbourhood",
        device="neighbourhood",
        attribution=ATTR_CBS,
        value_fn=lambda d: (d.neighbourhood or {}).get("name"),
        attrs_fn=lambda d: {
            "code": (d.neighbourhood or {}).get("code"),
            "district_code": (d.neighbourhood or {}).get("district_code"),
            "municipality": (d.neighbourhood or {}).get("municipality_name"),
            "municipality_code": (d.neighbourhood or {}).get("municipality_code"),
            "edition": (d.neighbourhood or {}).get("edition"),
        },
    ),
    HuisEnBuurtSensorDescription(
        key="gas_average",
        translation_key="gas_average",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement=UnitOfVolume.CUBIC_METERS,
        suggested_display_precision=0,
        value_fn=lambda d: _n(d, "gas"),
        attrs_fn=_energy_attrs("gas"),
    ),
    HuisEnBuurtSensorDescription(
        key="electricity_average",
        translation_key="electricity_average",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=0,
        value_fn=lambda d: _n(d, "electricity"),
        attrs_fn=_energy_attrs("electricity"),
    ),
    HuisEnBuurtSensorDescription(
        key="residents",
        translation_key="residents",
        device="neighbourhood",
        attribution=ATTR_CBS,
        value_fn=lambda d: _n(d, "residents"),
        attrs_fn=_year_attr("residents"),
    ),
    HuisEnBuurtSensorDescription(
        key="dwellings",
        translation_key="dwellings",
        device="neighbourhood",
        attribution=ATTR_CBS,
        value_fn=lambda d: _n(d, "dwellings"),
        attrs_fn=_year_attr("dwellings"),
    ),
    HuisEnBuurtSensorDescription(
        key="households",
        translation_key="households",
        device="neighbourhood",
        attribution=ATTR_CBS,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _n(d, "households"),
        attrs_fn=_year_attr("households"),
    ),
    HuisEnBuurtSensorDescription(
        key="household_size",
        translation_key="household_size",
        device="neighbourhood",
        attribution=ATTR_CBS,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _n(d, "household_size"),
        attrs_fn=_year_attr("household_size"),
    ),
    HuisEnBuurtSensorDescription(
        key="home_value",
        translation_key="home_value",
        device="neighbourhood",
        attribution=ATTR_CBS,
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement="EUR",
        suggested_display_precision=0,
        value_fn=_home_value,
        attrs_fn=_year_attr("home_value"),
    ),
    HuisEnBuurtSensorDescription(
        key="solar_share",
        translation_key="solar_share",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: _n(d, "solar_share"),
        attrs_fn=_year_attr("solar_share"),
    ),
    HuisEnBuurtSensorDescription(
        key="gas_free_share",
        translation_key="gas_free_share",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: _n(d, "gas_free_share"),
        attrs_fn=_year_attr("gas_free_share"),
    ),
    HuisEnBuurtSensorDescription(
        key="owner_occupied_share",
        translation_key="owner_occupied_share",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement=PERCENTAGE,
        entity_registry_enabled_default=False,
        value_fn=lambda d: _n(d, "owner_occupied_share"),
        attrs_fn=_year_attr("owner_occupied_share"),
    ),
    HuisEnBuurtSensorDescription(
        key="density",
        translation_key="density",
        device="neighbourhood",
        attribution=ATTR_CBS,
        native_unit_of_measurement="inhabitants/km²",
        entity_registry_enabled_default=False,
        value_fn=lambda d: _n(d, "density"),
        attrs_fn=_year_attr("density"),
    ),
    HuisEnBuurtSensorDescription(
        key="data_fetched",
        translation_key="data_fetched",
        device="neighbourhood",
        attribution=ATTR_OPEN_DATA,
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.fetched,
    ),
)


def _restriction(item: dict[str, Any]) -> dict[str, Any]:
    """One restriction for the attributes (without the internal id)."""
    return {k: v for k, v in item.items() if k != "id" and v is not None}


def _restrictions_at_address(data: HuisEnBuurtData) -> int | None:
    if data.restrictions is None:
        return None
    return len(data.restrictions.get("at_address") or [])


def _restrictions_nearby(data: HuisEnBuurtData) -> int | None:
    if data.restrictions is None:
        return None
    count: int = data.restrictions.get("count") or 0
    return count


PARCEL_SENSORS: tuple[HuisEnBuurtSensorDescription, ...] = (
    HuisEnBuurtSensorDescription(
        key="restrictions_at_address",
        translation_key="restrictions_at_address",
        device="parcel",
        attribution=ATTR_WKPB,
        value_fn=_restrictions_at_address,
        attrs_fn=lambda d: {
            "restrictions": [
                _restriction(x) for x in (d.restrictions or {}).get("at_address") or []
            ],
        },
    ),
    HuisEnBuurtSensorDescription(
        key="restrictions_nearby",
        translation_key="restrictions_nearby",
        device="parcel",
        attribution=ATTR_WKPB,
        value_fn=_restrictions_nearby,
        attrs_fn=lambda d: {
            "radius": (d.restrictions or {}).get("radius"),
            "by_group": (d.restrictions or {}).get("groups"),
            "nearest": [
                _restriction(x) for x in (d.restrictions or {}).get("nearest") or []
            ],
            "incomplete": (d.restrictions or {}).get("truncated"),
        },
    ),
    HuisEnBuurtSensorDescription(
        key="soil_type",
        translation_key="soil_type",
        device="parcel",
        attribution=ATTR_SOIL,
        device_class=SensorDeviceClass.ENUM,
        options=SOIL_OPTIONS,
        value_fn=lambda d: (d.soil or {}).get("group"),
        attrs_fn=lambda d: {
            "soil_name": (d.soil or {}).get("name"),
            "texture": (d.soil or {}).get("texture"),
            "soil_code": (d.soil or {}).get("code"),
            "survey": (d.soil or {}).get("survey"),
        },
    ),
)


def _house_type_sensors(house_type: str) -> tuple[HuisEnBuurtSensorDescription, ...]:
    """Averages for the chosen house type in the neighbourhood."""

    def value(key: str) -> Callable[[HuisEnBuurtData], Any]:
        return lambda data: _n(data, key)

    def attrs(key: str) -> Callable[[HuisEnBuurtData], dict[str, Any]]:
        return lambda data: {
            "house_type": house_type,
            "year": _nv(data, key).get("year"),
        }

    return tuple(
        HuisEnBuurtSensorDescription(
            key=f"{kind}_house_type",
            translation_key=f"{kind}_house_type",
            device="neighbourhood",
            attribution=ATTR_CBS,
            native_unit_of_measurement=unit,
            suggested_display_precision=0,
            value_fn=value(f"{kind}_{house_type}"),
            attrs_fn=attrs(f"{kind}_{house_type}"),
        )
        for kind, unit in (
            ("gas", UnitOfVolume.CUBIC_METERS),
            ("electricity", UnitOfEnergy.KILO_WATT_HOUR),
        )
    )


def _comparison_sensor(kind: str) -> HuisEnBuurtSensorDescription:
    unit = "m³" if kind == "gas" else "kWh"

    def attrs(data: HuisEnBuurtData) -> dict[str, Any]:
        item = data.comparison.get(kind) or {}
        return {
            "own_usage": item.get("own"),
            "reference_usage": item.get("reference"),
            "unit": unit,
            "reference": item.get("reference_kind"),
            "reference_year": item.get("reference_year"),
            "days": item.get("days"),
            "reason": item.get("reason"),
        }

    return HuisEnBuurtSensorDescription(
        key=f"{kind}_comparison",
        translation_key=f"{kind}_comparison",
        device="home",
        attribution=ATTR_COMPARE,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda d: (d.comparison.get(kind) or {}).get("ratio"),
        attrs_fn=attrs,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HuisEnBuurtConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    descriptions: list[HuisEnBuurtSensorDescription] = [
        *HOME_SENSORS,
        *NEIGHBOURHOOD_SENSORS,
        *PARCEL_SENSORS,
    ]
    if entry.options.get(CONF_USE_3DBAG, True):
        descriptions.extend(ROOF_SENSORS)
    house_type = entry.options.get(CONF_HOUSE_TYPE, HOUSE_TYPE_NONE)
    if house_type != HOUSE_TYPE_NONE:
        descriptions.extend(_house_type_sensors(house_type))
    if entry.options.get(CONF_GAS_ENTITY):
        descriptions.append(_comparison_sensor("gas"))
    if entry.options.get(CONF_ELECTRICITY_ENTITY):
        descriptions.append(_comparison_sensor("electricity"))
    # Remove entities that the current options no longer provide (for
    # example roof sensors after switching 3DBAG off).
    registry = er.async_get(hass)
    wanted = {f"{entry.entry_id}_{d.key}" for d in descriptions}
    for reg_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg_entry.domain == "sensor" and reg_entry.unique_id not in wanted:
            registry.async_remove(reg_entry.entity_id)
    async_add_entities(
        HuisEnBuurtSensor(coordinator, description) for description in descriptions
    )


class HuisEnBuurtSensor(HuisEnBuurtEntity, SensorEntity):
    """A Home & Neighbourhood sensor."""

    entity_description: HuisEnBuurtSensorDescription

    def __init__(
        self,
        coordinator: HuisEnBuurtCoordinator,
        description: HuisEnBuurtSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, description.device, description.key)
        self.entity_description = description
        self._attr_attribution = description.attribution

    @property
    def native_value(self) -> str | int | float | datetime | None:
        """Return the value."""
        value: str | int | float | datetime | None = self.entity_description.value_fn(
            self.coordinator.data
        )
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes (data year, method)."""
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
