"""Config flow for Home & Neighbourhood NL."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_ADDRESS, CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
import probatio

from . import async_user_agent
from .api import (
    AddressSuggestion,
    HuisEnBuurtClient,
    PdokConnectionError,
    PdokError,
)
from .const import (
    CONF_ADDRESS_ID,
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_HOUSE_TYPE,
    CONF_OBJECT_ID,
    CONF_OBJECT_TYPE,
    CONF_USE_3DBAG,
    DOMAIN,
    HOUSE_TYPE_NONE,
    HOUSE_TYPES,
)
from .coordinator import HuisEnBuurtConfigEntry

DEFAULT_TITLE = "Home & Neighbourhood NL"


class HuisEnBuurtConfigFlow(ConfigFlow, domain=DOMAIN):
    """Search an address, pick it from a list, store only BAG ids + point."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise the flow."""
        self._suggestions: list[AddressSuggestion] = []

    async def _client(self) -> HuisEnBuurtClient:
        return HuisEnBuurtClient(
            async_get_clientsession(self.hass), await async_user_agent(self.hass)
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for an address (street + number + town, or postcode + number)."""
        return await self._async_search("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick a different address for an existing entry."""
        return await self._async_search("reconfigure", user_input)

    async def _async_search(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            query = user_input[CONF_ADDRESS].strip()
            if len(query) < 3:
                errors[CONF_ADDRESS] = "too_short"
            else:
                try:
                    self._suggestions = await (await self._client()).async_search(query)
                except PdokError:
                    errors["base"] = "cannot_connect"
                else:
                    if self._suggestions:
                        return await self.async_step_pick()
                    errors[CONF_ADDRESS] = "no_results"
        return self.async_show_form(
            step_id=step_id,
            data_schema=probatio.Schema(
                {probatio.Required(CONF_ADDRESS): TextSelector()}
            ),
            errors=errors,
        )

    async def async_step_pick(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the right address from the search results."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                address = await (await self._client()).async_get_address(
                    user_input[CONF_ADDRESS_ID]
                )
            except PdokConnectionError:
                errors["base"] = "cannot_connect"
            except PdokError:
                errors["base"] = "unusable_address"
            else:
                data = {
                    CONF_ADDRESS_ID: address.address_id,
                    CONF_OBJECT_ID: address.object_id,
                    CONF_OBJECT_TYPE: address.object_type,
                    CONF_LATITUDE: address.latitude,
                    CONF_LONGITUDE: address.longitude,
                }
                # Title = town only, so the street address never shows up in
                # titles, logs or notifications.
                title = address.city or DEFAULT_TITLE
                await self.async_set_unique_id(address.object_id)
                if self.source == SOURCE_RECONFIGURE:
                    entry = self._get_reconfigure_entry()
                    if address.object_id != entry.unique_id:
                        self._abort_if_unique_id_configured()
                    return self.async_update_reload_and_abort(
                        entry, unique_id=address.object_id, title=title, data=data
                    )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=title, data=data)

        options = [
            SelectOptionDict(value=s.address_id, label=s.label)
            for s in self._suggestions
        ]
        return self.async_show_form(
            step_id="pick",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_ADDRESS_ID, default=options[0]["value"]
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    )
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: HuisEnBuurtConfigEntry,
    ) -> HuisEnBuurtOptionsFlow:
        """Return the options flow."""
        return HuisEnBuurtOptionsFlow()


class HuisEnBuurtOptionsFlow(OptionsFlowWithReload):
    """House type, own meters for the comparison, 3DBAG on/off."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        opts = self.config_entry.options
        schema: dict[Any, Any] = {
            probatio.Required(
                CONF_HOUSE_TYPE, default=opts.get(CONF_HOUSE_TYPE, HOUSE_TYPE_NONE)
            ): SelectSelector(
                SelectSelectorConfig(
                    options=list(HOUSE_TYPES),
                    translation_key=CONF_HOUSE_TYPE,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            probatio.Optional(
                CONF_GAS_ENTITY,
                description={"suggested_value": opts.get(CONF_GAS_ENTITY)},
            ): EntitySelector(
                EntitySelectorConfig(
                    domain="sensor", device_class=SensorDeviceClass.GAS
                )
            ),
            probatio.Optional(
                CONF_ELECTRICITY_ENTITY,
                description={"suggested_value": opts.get(CONF_ELECTRICITY_ENTITY)},
            ): EntitySelector(
                EntitySelectorConfig(
                    domain="sensor", device_class=SensorDeviceClass.ENERGY
                )
            ),
            probatio.Required(
                CONF_USE_3DBAG, default=opts.get(CONF_USE_3DBAG, True)
            ): BooleanSelector(),
        }
        return self.async_show_form(step_id="init", data_schema=probatio.Schema(schema))
