"""Home & Neighbourhood NL: your home and neighbourhood from Dutch open data."""

from __future__ import annotations

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from .api import HuisEnBuurtClient
from .const import DOMAIN, STORAGE_VERSION
from .coordinator import HuisEnBuurtConfigEntry, HuisEnBuurtCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_user_agent(hass: HomeAssistant) -> str:
    """Return a descriptive User-Agent without personal data."""
    integration = await async_get_integration(hass, DOMAIN)
    return (
        f"HomeAssistant-HuisEnBuurtNL/{integration.version} "
        "(+https://github.com/the-cyberspace/home-and-neighbourhood-nl)"
    )


async def async_setup_entry(hass: HomeAssistant, entry: HuisEnBuurtConfigEntry) -> bool:
    """Set up Home & Neighbourhood NL from a config entry."""
    client = HuisEnBuurtClient(
        async_get_clientsession(hass), await async_user_agent(hass)
    )
    coordinator = HuisEnBuurtCoordinator(
        hass,
        entry,
        client,
        entry.data[CONF_LATITUDE],
        entry.data[CONF_LONGITUDE],
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: HuisEnBuurtConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(
    hass: HomeAssistant, entry: HuisEnBuurtConfigEntry
) -> None:
    """Remove the local cache and any repair issues of this entry."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
    for kind in ("gas", "electricity"):
        ir.async_delete_issue(hass, DOMAIN, f"missing_{kind}_entity_{entry.entry_id}")
