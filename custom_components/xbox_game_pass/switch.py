"""Cloud filter of the recommendations, and the watchlist's filling from the consoles."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_ON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import GamePassConfigEntry
from .const import CLOUD_FILTER_KEY, PLATFORM_ALL, WATCH_INSTALLED_KEY
from .coordinator import GamePassCoordinator
from .entity import GamePassEntity
from .watchlist import SOURCE_INSTALLED

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the cloud filter and the filling of the watchlist, where they apply."""
    coordinator = entry.runtime_data
    entities: list[SwitchEntity] = []
    if coordinator.has_cloud:
        entities.append(CloudFilter(coordinator))
    if coordinator.can_watch_installed:
        entities.append(WatchInstalled(coordinator))
    async_add_entities(entities)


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


class WatchInstalled(GamePassEntity, SwitchEntity):
    """Put the Game Pass games installed on the consoles on the watchlist.

    The consoles come from the Xbox integration. The value is kept with the watchlist.
    """

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the switch."""
        super().__init__(coordinator, PLATFORM_ALL, WATCH_INSTALLED_KEY)

    @property
    def available(self) -> bool:
        """A setting, also while Microsoft cannot be reached."""
        return True

    @property
    def is_on(self) -> bool:
        """True while installed games are put on the watchlist."""
        return self.coordinator.watch_installed

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """How many consoles answered, and what came of it."""
        coordinator = self.coordinator
        installed = coordinator.installed_ids
        return {
            "consoles": coordinator.consoles,
            "installed_games": len(installed) if installed is not None else None,
            "watched_games": sum(i.source == SOURCE_INSTALLED for i in coordinator.watchlist),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Fill the watchlist from the consoles."""
        await self.coordinator.async_set_watch_installed(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop; the games it added leave the watchlist."""
        await self.coordinator.async_set_watch_installed(False)
