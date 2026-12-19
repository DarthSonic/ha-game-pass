"""The lead time of the watchlist."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GamePassConfigEntry
from .const import MAX_WATCH_DAYS, PLATFORM_ALL, WATCH_DAYS_KEY
from .coordinator import GamePassCoordinator
from .entity import GamePassEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the watchlist's lead time."""
    async_add_entities([WatchDays(entry.runtime_data)])


class WatchDays(GamePassEntity, NumberEntity):
    """How many days before a watched game leaves the last call comes; 0 sends none.

    The value is kept with the watchlist, so it is there before the first check.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0
    _attr_native_max_value = MAX_WATCH_DAYS
    _attr_native_step = 1
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the lead time."""
        super().__init__(coordinator, PLATFORM_ALL, WATCH_DAYS_KEY)

    @property
    def available(self) -> bool:
        """A setting, also while Microsoft cannot be reached."""
        return True

    @property
    def native_value(self) -> int:
        """The days before a departure."""
        return self.coordinator.watch_days

    async def async_set_native_value(self, value: float) -> None:
        """Change the lead time."""
        await self.coordinator.async_set_watch_days(round(value))
