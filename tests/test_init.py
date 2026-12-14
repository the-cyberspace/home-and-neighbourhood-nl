"""Setup, unload, caching and refresh tests."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import DOMAIN

from .conftest import register_open_data

pytestmark = pytest.mark.freeze_time("2026-12-13 12:00:00+00:00")


def _remote_calls(aioclient_mock: AiohttpClientMocker) -> int:
    return len(aioclient_mock.mock_calls)


async def test_setup_and_unload(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The entry loads, creates two service devices and unloads."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.gouda_home_build_year").state == "1459"

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry_when_offline(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Without cache and without PDOK the entry retries later."""
    register_open_data(aioclient_mock, status=503)
    mock_config_entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_cache_survives_restart_and_outage(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Data is cached; a reload does not download; an outage keeps the data."""
    register_open_data(aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    first = _remote_calls(aioclient_mock)
    assert first >= 5
    assert f"{DOMAIN}.{mock_config_entry.entry_id}" in hass_storage

    # Reload: served from the cache, no new requests.
    assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert _remote_calls(aioclient_mock) == first

    # Daily wake-ups within 30 days: still no requests.
    freezer.tick(timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _remote_calls(aioclient_mock) == first

    # After 31 days PDOK is down: data stays, one INFO line, nothing leaks.
    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock, status=503)
    freezer.tick(timedelta(days=31))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.gouda_home_build_year").state == "1459"
    ours = "\n".join(
        r.getMessage() for r in caplog.records if r.name.startswith("custom_components")
    )
    assert "keeping the cached data" in ours
    for secret in ("52.01", "4.71", "Markt", "Gouda", "0513"):
        assert secret not in ours
    failed = _remote_calls(aioclient_mock)
    assert failed >= 1

    # Within the retry back-off: no new requests.
    freezer.tick(timedelta(hours=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _remote_calls(aioclient_mock) == failed

    # Back online after the next daily run: refreshed and logged once.
    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock)
    freezer.tick(timedelta(days=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _remote_calls(aioclient_mock) >= 5
    assert "Open data refreshed again" in caplog.text


async def test_remove_entry_deletes_cache(
    hass: HomeAssistant,
    open_data: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    """Removing the entry removes the local cache."""
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    key = f"{DOMAIN}.{mock_config_entry.entry_id}"
    assert key in hass_storage
    assert await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage
