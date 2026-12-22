"""Base entity for Home & Neighbourhood NL."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HuisEnBuurtCoordinator

DEVICE_MODELS: dict[str, tuple[str, str]] = {
    "home": ("Kadaster (BAG) via PDOK", "BAG / 3DBAG"),
    "neighbourhood": ("CBS via PDOK", "Kerncijfers Wijken en Buurten"),
    "parcel": ("Kadaster and BRO via PDOK", "WKPB / BRO Bodemkaart"),
}


class HuisEnBuurtEntity(CoordinatorEntity[HuisEnBuurtCoordinator]):
    """Common device and naming."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: HuisEnBuurtCoordinator, device: str, key: str
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{key}"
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
