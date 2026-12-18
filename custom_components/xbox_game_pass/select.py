"""Filters for the recommendations sensor: genre and platform."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import GamePassConfigEntry
from .const import FILTER_ALL, PLATFORM_ALL
from .coordinator import GamePassCoordinator
from .entity import GamePassEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the filter selects."""
    coordinator = entry.runtime_data
    async_add_entities([GenreFilter(coordinator), PlatformFilter(coordinator)])


class _FilterSelect(GamePassEntity, SelectEntity, RestoreEntity):
    """A filter that keeps its value over restarts."""

    _attr_entity_category = EntityCategory.CONFIG
    filter_key: str

    def __init__(self, coordinator: GamePassCoordinator, key: str) -> None:
        super().__init__(coordinator, PLATFORM_ALL, key)

    def _choices(self) -> list[str]:
        raise NotImplementedError

    @property
    def options(self) -> list[str]:
        """The choices, always with the current one."""
        choices = [FILTER_ALL, *self._choices()]
        current = self.coordinator.filters[self.filter_key]
        if current not in choices:
            choices.append(current)
        return choices

    @property
    def current_option(self) -> str | None:
        """The chosen filter."""
        return self.coordinator.filters[self.filter_key]

    async def async_select_option(self, option: str) -> None:
        """Change the filter and update the recommendations."""
        self.coordinator.filters[self.filter_key] = option
        self.coordinator.async_update_listeners()

    async def async_added_to_hass(self) -> None:
        """Restore the last filter."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in ("unknown", "unavailable", ""):
            self.coordinator.filters[self.filter_key] = last.state
            self.coordinator.async_update_listeners()


class GenreFilter(_FilterSelect):
    """Genre of the recommendations."""

    filter_key = "genre"

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the genre filter."""
        super().__init__(coordinator, "genre_filter")

    def _choices(self) -> list[str]:
        return list(self.coordinator.data.genres) if self.coordinator.data else []


class PlatformFilter(_FilterSelect):
    """Platform of the recommendations."""

    filter_key = "platform"

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the platform filter."""
        super().__init__(coordinator, "platform_filter")

    def _choices(self) -> list[str]:
        return list(self.coordinator.platforms)
