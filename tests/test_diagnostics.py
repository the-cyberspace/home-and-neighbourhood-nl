"""Diagnostics never contain the address, coordinates or exact figures."""

from __future__ import annotations

import json

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import CONF_GAS_ENTITY
from custom_components.huis_en_buurt.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import ADDRESS_ID, OBJECT_ID, PAND_ID

pytestmark = pytest.mark.freeze_time("2026-12-13 12:00:00+00:00")


async def test_diagnostics_redacted(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Only structure, years and redacted markers are exported."""
    mock_config_entry.add_to_hass(hass)
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry, options={CONF_GAS_ENTITY: "sensor.gas_meter"}
    )
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)
    text = json.dumps(diag)
    for secret in (
        ADDRESS_ID,
        OBJECT_ID,
        PAND_ID,
        "52.011",
        "4.710",
        "Gouda",
        "Nieuwe Markt",
        "BU0513",
        "GM0513",
        "1459",
        "1311",
        "sensor.gas_meter",
        "monument",
        "Duinvaaggronden",
        "Zd21",
        "Staat",
    ):
        assert secret not in text, secret
    assert diag["entry"]["title"] == "**REDACTED**"
    assert diag["last_update_success"] is True
    assert "build_year" in diag["data"]["building"]
    assert diag["data"]["neighbourhood"]["value_years"]["gas"] == 2024
    assert diag["data"]["restrictions"] == {
        "count": 12,
        "at_address": 1,
        "groups": {"Erfgoedwet": 8, "Gemeentewet": 4},
        "truncated": False,
    }
    assert diag["data"]["soil"] == {"group": "sand"}
