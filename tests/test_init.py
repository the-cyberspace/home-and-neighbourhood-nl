"""Setup, unload, caching and refresh tests."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.huis_en_buurt.const import DOMAIN

from .conftest import SOIL_URL, WKPB_URL, register_open_data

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


def _calls_to(aioclient_mock: AiohttpClientMocker, prefix: str) -> int:
    return sum(
        1 for call in aioclient_mock.mock_calls if str(call[1]).startswith(prefix)
    )


async def test_restrictions_and_soil_refresh_on_their_own(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Restrictions weekly, soil monthly; failures keep the old values."""
    wkpb = WKPB_URL.split("{", 1)[0]
    register_open_data(aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert _calls_to(aioclient_mock, wkpb) == 2
    assert _calls_to(aioclient_mock, SOIL_URL) == 1
    stored = hass_storage[f"{DOMAIN}.{mock_config_entry.entry_id}"]["data"]
    assert stored["restrictions"]["count"] == 12
    assert stored["soil"]["group"] == "sand"

    # After 8 days only the restrictions are fetched again.
    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock)
    freezer.tick(timedelta(days=8))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert _calls_to(aioclient_mock, wkpb) == 2
    assert _calls_to(aioclient_mock, SOIL_URL) == 0
    assert _remote_calls(aioclient_mock) == 2

    # A week later PDOK fails: the old values stay, and no retry within 6 h.
    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock, status=503)
    freezer.tick(timedelta(days=8))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    failed = _remote_calls(aioclient_mock)
    assert failed == 1  # the first collection fails, the rest is skipped
    state = hass.states.get("sensor.gouda_plot_public_restrictions_nearby")
    assert state.state == "12"
    coordinator = mock_config_entry.runtime_data
    await coordinator.async_refresh()
    assert _remote_calls(aioclient_mock) == failed

    # Without cached main data (or for another address) nothing is fetched.
    coordinator._remote = None
    await coordinator._async_refresh_extras(coordinator._last_attempt)
    assert _remote_calls(aioclient_mock) == failed


async def test_upgrade_fetches_only_the_new_data(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    """A cache from 0.2.x gets restrictions and soil without a full download."""
    register_open_data(aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    key = f"{DOMAIN}.{mock_config_entry.entry_id}"
    old = dict(hass_storage[key]["data"])
    for extra in ("restrictions", "restrictions_fetched", "soil", "soil_fetched"):
        old.pop(extra)
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    hass_storage[key]["data"] = old

    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert _remote_calls(aioclient_mock) == 3
    assert hass.states.get("sensor.gouda_plot_soil_type").state == "sand"
    assert hass.states.get("sensor.gouda_home_build_year").state == "1459"


async def test_main_refresh_keeps_restrictions_and_soil(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The monthly main refresh does not throw away fresh restrictions."""
    register_open_data(aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    coordinator = mock_config_entry.runtime_data
    # Pretend the restrictions were refreshed just now, the main data 31 days ago.
    freezer.tick(timedelta(days=31))
    coordinator._remote["restrictions_fetched"] = dt_util.utcnow().isoformat()
    aioclient_mock.clear_requests()
    register_open_data(aioclient_mock)
    await coordinator.async_refresh()
    wkpb = WKPB_URL.split("{", 1)[0]
    assert _calls_to(aioclient_mock, wkpb) == 0
    assert _calls_to(aioclient_mock, SOIL_URL) == 1
    assert coordinator.data.restrictions["count"] == 12
