"""Own consumption from long-term statistics (recorder, local only)."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.huis_en_buurt.coordinator import async_own_usage

pytestmark = pytest.mark.freeze_time("2026-12-13 12:00:00+00:00")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations() -> None:
    """Override: the recorder must start before hass; no integration is loaded."""


@pytest.mark.parametrize(("days", "expected_days"), [(400, 365), (100, 100)])
async def test_own_usage_from_statistics(
    recorder_mock: Recorder, hass: HomeAssistant, days: int, expected_days: int
) -> None:
    """Sum of the daily change over the last 365 full days, in m³."""
    end = dt_util.start_of_local_day()
    start = end - timedelta(days=days)
    hours = int((end - start).total_seconds() // 3600)
    stats = [
        {"start": start + timedelta(hours=h), "state": 0.1 * h, "sum": 0.1 * h}
        for h in range(hours)
    ]
    async_import_statistics(
        hass,
        {
            "mean_type": StatisticMeanType.NONE,
            "has_sum": True,
            "name": None,
            "source": "recorder",
            "statistic_id": "sensor.gas_meter",
            "unit_class": "volume",
            "unit_of_measurement": "m³",
        },
        stats,
    )
    await async_wait_recording_done(hass)
    result = await async_own_usage(hass, "sensor.gas_meter")
    assert result is not None
    total, covered = result
    assert covered == expected_days
    assert total == pytest.approx(
        0.1 * 24 * min(days, 365) - (0.1 if days <= 365 else 0), abs=0.2
    )


async def test_own_usage_without_statistics(
    recorder_mock: Recorder, hass: HomeAssistant
) -> None:
    """No statistics → None."""
    assert await async_own_usage(hass, "sensor.nothing") is None


async def test_own_usage_without_recorder(hass: HomeAssistant) -> None:
    """Without the recorder the comparison is simply skipped."""
    assert await async_own_usage(hass, "sensor.gas_meter") is None
