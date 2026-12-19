"""Long-term statistics: the count of 0.3's reminders goes on as the count of watched games."""

from __future__ import annotations

from datetime import timedelta
from functools import partial

import pytest
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics, get_metadata
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from .conftest import FakeCatalog
from .test_init import setup, state

STATISTIC_ID = "sensor.game_pass_overall_watched_games"


@pytest.fixture
def mock_recorder_before_hass(async_test_recorder) -> None:
    """The recorder's database comes before Home Assistant (which the autouse fixtures start)."""


def import_hours(hass: HomeAssistant, unit: str) -> None:
    """Statistics of the sensor from two hours ago, in this unit."""
    async_import_statistics(
        hass,
        {
            "mean_type": StatisticMeanType.ARITHMETIC,
            "has_sum": False,
            "name": None,
            "source": "recorder",
            "statistic_id": STATISTIC_ID,
            "unit_class": None,
            "unit_of_measurement": unit,
        },
        [
            {
                "start": dt_util.utcnow().replace(minute=0, second=0, microsecond=0)
                - timedelta(hours=2),
                "mean": 1.0,
                "min": 1.0,
                "max": 1.0,
            }
        ],
    )


async def unit_after_setup(
    recorder: Recorder, hass: HomeAssistant, entry: MockConfigEntry
) -> str | None:
    await async_wait_recording_done(hass)
    await setup(hass, entry)
    assert state(hass, entry, "sensor", "all", "reminders").entity_id == STATISTIC_ID
    await async_wait_recording_done(hass)
    metadata = await recorder.async_add_executor_job(
        partial(get_metadata, hass, statistic_ids={STATISTIC_ID})
    )
    return metadata[STATISTIC_ID][1]["unit_of_measurement"]


@pytest.mark.parametrize("old", ["reminders", "Erinnerungen"])
async def test_statistics_go_on_under_the_new_unit(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    old: str,
) -> None:
    """The unit of 0.3, in English or German, becomes the one of the watchlist."""
    import_hours(hass, old)
    assert await unit_after_setup(recorder_mock, hass, entry) == "games"


async def test_a_unit_set_by_hand_stays(
    recorder_mock: Recorder, hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Only the units of 0.3 are changed."""
    import_hours(hass, "Stück")
    assert await unit_after_setup(recorder_mock, hass, entry) == "Stück"
