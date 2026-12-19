"""Cloud filter for the recommendations sensor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import GamePassConfigEntry
from .const import CLOUD_FILTER_KEY, PLATFORM_ALL
from .coordinator import GamePassCoordinator
from .entity import GamePassEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the cloud filter, for plans that include cloud gaming."""
    coordinator = entry.runtime_data
    if coordinator.has_cloud:
        async_add_entities([CloudFilter(coordinator)])


class CloudFilter(GamePassEntity, SwitchEntity, RestoreEntity):
    """Only recommend games that stream from the cloud."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the filter."""
        super().__init__(coordinator, PLATFORM_ALL, CLOUD_FILTER_KEY)

    @property
    def is_on(self) -> bool:
        """True when only cloud games are recommended."""
        return bool(self.coordinator.filters["cloud_only"])

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Recommend only cloud games."""
        self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Recommend all games."""
        self._set(False)

    def _set(self, value: bool) -> None:
        self.coordinator.filters["cloud_only"] = value
        self.coordinator.async_update_listeners()

    async def async_added_to_hass(self) -> None:
        """Restore the last value."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state in ("on", "off"):
            self._set(last.state == STATE_ON)
