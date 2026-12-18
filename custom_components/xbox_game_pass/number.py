"""Minimum rating filter for the recommendations sensor."""

from __future__ import annotations

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GamePassConfigEntry
from .const import PLATFORM_ALL
from .coordinator import GamePassCoordinator
from .entity import GamePassEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the rating filter."""
    async_add_entities([MinimumRating(entry.runtime_data)])


class MinimumRating(GamePassEntity, RestoreNumber):
    """Only recommend games with at least this many stars."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0.0
    _attr_native_max_value = 5.0
    _attr_native_step = 0.5
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the filter."""
        super().__init__(coordinator, PLATFORM_ALL, "min_rating")

    @property
    def native_value(self) -> float:
        """The minimum rating."""
        return float(self.coordinator.filters["min_rating"])

    async def async_set_native_value(self, value: float) -> None:
        """Change the filter and update the recommendations."""
        self.coordinator.filters["min_rating"] = value
        self.coordinator.async_update_listeners()

    async def async_added_to_hass(self) -> None:
        """Restore the last value."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self.coordinator.filters["min_rating"] = float(last.native_value)
            self.coordinator.async_update_listeners()
