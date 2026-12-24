"""Base entity for Home & Neighbourhood NL."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import slugify

from .const import DOMAIN
from .coordinator import HuisEnBuurtCoordinator

DEVICE_MODELS: dict[str, tuple[str, str]] = {
    "home": ("Kadaster (BAG) via PDOK", "BAG / 3DBAG"),
    "neighbourhood": ("CBS via PDOK", "Kerncijfers Wijken en Buurten"),
    "parcel": ("Kadaster and BRO via PDOK", "WKPB / BRO Bodemkaart"),
}


# English device part of the suggested entity ID, the same as the English device
# names ("{location} home" and so on).
DEVICE_OBJECT_IDS: dict[str, str] = {
    "home": "home",
    "neighbourhood": "neighbourhood",
    "parcel": "plot",
}

# Object ID part per entity key: the English entity name from
# translations/en.json, slugified (tests/test_sensor.py checks they match).
# This keeps new IDs the same as in an English installation.
KEY_OBJECT_IDS: dict[str, str] = {
    "build_year": "build_year",
    "floor_area": "floor_area",
    "intended_use": "intended_use",
    "ridge_height": "ridge_height",
    "roof_height_median": "median_roof_height",
    "roof_area": "roof_area",
    "neighbourhood": "name",
    "gas_average": "average_gas_use_per_home",
    "electricity_average": "average_electricity_use_per_home",
    "gas_house_type": "average_gas_use_for_my_house_type",
    "electricity_house_type": "average_electricity_use_for_my_house_type",
    "residents": "residents",
    "dwellings": "homes",
    "households": "households",
    "household_size": "average_household_size",
    "home_value": "average_home_value_woz",
    "solar_share": "homes_with_solar_panels",
    "gas_free_share": "gas_free_homes",
    "owner_occupied_share": "owner_occupied_homes",
    "density": "population_density",
    "data_fetched": "open_data_fetched",
    "gas_comparison": "gas_use_compared_to_neighbourhood",
    "electricity_comparison": "electricity_use_compared_to_neighbourhood",
    "restrictions_at_address": "public_restrictions_on_the_parcel",
    "restrictions_nearby": "public_restrictions_nearby",
    "soil_type": "soil_type",
}


def suggested_entity_id(
    platform: Platform, location: str, device: str, key: str
) -> str:
    """Return the English entity ID suggested for a new entity.

    Home Assistant derives entity IDs from the translated names, so a Dutch
    installation would get sensor.gouda_woning_bouwjaar. The suggestion keeps
    them English in every language. It only applies to new entities: the
    entity registry keeps the IDs of entities that already exist.
    """
    object_id = slugify(
        f"{location} {DEVICE_OBJECT_IDS[device]} {KEY_OBJECT_IDS.get(key, key)}"
    )
    return f"{platform}.{object_id}"


class HuisEnBuurtEntity(CoordinatorEntity[HuisEnBuurtCoordinator]):
    """Common device and naming."""

    _attr_has_entity_name = True
    _platform: Platform = Platform.SENSOR

    def __init__(
        self, coordinator: HuisEnBuurtCoordinator, device: str, key: str
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{key}"
        self.entity_id = suggested_entity_id(
            self._platform, coordinator.config_entry.title, device, key
        )
        manufacturer, model = DEVICE_MODELS[device]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{device}")},
            entry_type=DeviceEntryType.SERVICE,
            translation_key=device,
            # The device name carries the entry title (the town), as many core
            # integrations do: "Gouda home" gives entity IDs such as
            # sensor.gouda_home_build_year, unique per entry.
            translation_placeholders={"location": coordinator.config_entry.title},
            manufacturer=manufacturer,
            model=model,
        )
