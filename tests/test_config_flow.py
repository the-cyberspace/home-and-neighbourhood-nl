"""Config flow tests."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_ADDRESS, CONF_LATITUDE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import (
    CONF_ADDRESS_ID,
    CONF_ELECTRICITY_ENTITY,
    CONF_GAS_ENTITY,
    CONF_HOUSE_TYPE,
    CONF_OBJECT_ID,
    CONF_USE_3DBAG,
    DOMAIN,
)

from .conftest import ADDRESS_ID, BAG, LAT, OBJECT_ID, SEARCH_URL, load


async def _to_pick(hass: HomeAssistant) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: "Markt 1 Gouda"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pick"
    return result


async def test_full_flow(hass: HomeAssistant, open_data: AiohttpClientMocker) -> None:
    """Search, pick and create an entry with only ids and the point."""
    result = await _to_pick(hass)
    options = result["data_schema"].schema[CONF_ADDRESS_ID].config["options"]
    assert options[0] == {
        "value": ADDRESS_ID,
        "label": "Markt 1, 2801JG Gouda, Gouda (Zuid-Holland)",
    }
    assert len(options) == 3
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Gouda"
    assert result["result"].unique_id == OBJECT_ID
    assert result["data"][CONF_OBJECT_ID] == OBJECT_ID
    assert result["data"][CONF_LATITUDE] == pytest.approx(LAT)
    # The street address itself is never stored.
    assert "Markt" not in str(result["data"])


@pytest.mark.parametrize(
    ("query", "error"),
    [
        ("ab", {CONF_ADDRESS: "too_short"}),
        ("Nergensstraat 999", {CONF_ADDRESS: "no_results"}),
    ],
)
async def test_search_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    query: str,
    error: dict[str, str],
) -> None:
    """Too short and no results show an error on the field."""
    aioclient_mock.get(SEARCH_URL, json={"type": "FeatureCollection", "features": []})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: query}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == error


async def test_search_cannot_connect_then_recover(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A PDOK outage shows cannot_connect; the flow can be retried."""
    aioclient_mock.get(SEARCH_URL, status=503)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: "Markt 1 Gouda"}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(SEARCH_URL, json=load("search.json"))
    aioclient_mock.get(f"{BAG}/adres/items/{ADDRESS_ID}", json=load("adres.json"))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: "Markt 1 Gouda"}
    )
    assert result["step_id"] == "pick"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("status", "payload", "error"),
    [
        (503, None, "cannot_connect"),
        (
            200,
            {"type": "Feature", "properties": {}, "geometry": None},
            "unusable_address",
        ),
    ],
)
async def test_pick_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    status: int,
    payload: dict[str, Any] | None,
    error: str,
) -> None:
    """Errors while resolving the chosen address."""
    aioclient_mock.get(SEARCH_URL, json=load("search.json"))
    aioclient_mock.get(f"{BAG}/adres/items/{ADDRESS_ID}", status=status, json=payload)
    result = await _to_pick(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pick"
    assert result["errors"] == {"base": error}


async def test_already_configured(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The same address cannot be added twice."""
    mock_config_entry.add_to_hass(hass)
    result = await _to_pick(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_other_address(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    entry_data: dict[str, Any],
) -> None:
    """Reconfigure moves the entry to another address (new unique id)."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Elders",
        unique_id="0000010000000001",
        data={**entry_data, CONF_OBJECT_ID: "0000010000000001"},
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: "Markt 1 Gouda"}
    )
    assert result["step_id"] == "pick"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.unique_id == OBJECT_ID
    assert entry.data[CONF_OBJECT_ID] == OBJECT_ID
    assert entry.title == "Gouda"


async def test_reconfigure_to_address_of_other_entry(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entry_data: dict[str, Any],
) -> None:
    """Reconfigure cannot take an address that another entry already uses."""
    mock_config_entry.add_to_hass(hass)
    other = MockConfigEntry(
        domain=DOMAIN,
        title="Elders",
        unique_id="0000010000000001",
        data={**entry_data, CONF_OBJECT_ID: "0000010000000001"},
    )
    other.add_to_hass(hass)
    result = await other.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: "Markt 1 Gouda"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS_ID: ADDRESS_ID}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert other.unique_id == "0000010000000001"


async def test_options_flow(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Options are stored and the entry reloads."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HOUSE_TYPE: "terraced",
            CONF_GAS_ENTITY: "sensor.gas_meter",
            CONF_ELECTRICITY_ENTITY: "sensor.grid_import",
            CONF_USE_3DBAG: False,
        },
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options[CONF_HOUSE_TYPE] == "terraced"
    assert mock_config_entry.options[CONF_USE_3DBAG] is False
    assert hass.states.get("sensor.gouda_home_ridge_height") is None
    assert hass.states.get(
        "sensor.gouda_neighbourhood_average_gas_use_for_my_house_type"
    )
