"""Event entities: one per platform, fired when the Game Pass lists change."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GamePassConfigEntry
from .const import EVENT_TYPES, PLATFORM_ALL
from .coordinator import GamePassCoordinator
from .entity import NEWS_KEY, GamePassEntity, news_entity_id

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one event entity per platform."""
    coordinator = entry.runtime_data
    async_add_entities(
        GamePassEvent(coordinator, platform) for platform in coordinator.view_platforms
    )


class GamePassEvent(GamePassEntity, EventEntity):
    """Fires 'added', 'announced', 'leaving' or 'reminder' with the games of one check."""

    _attr_event_types = EVENT_TYPES
    _unrecorded_attributes = frozenset({"games"})

    def __init__(self, coordinator: GamePassCoordinator, platform: str) -> None:
        """Set up the event entity."""
        super().__init__(coordinator, platform, NEWS_KEY)

    async def async_added_to_hass(self) -> None:
        """Listen for changes of this platform's lists."""
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_add_event_listener(self.game_pass_platform, self._handle_news)
        )

    @callback
    def _handle_news(
        self, event_type: str, games: list[dict[str, Any]], extra: dict[str, Any]
    ) -> None:
        data: dict[str, Any] = {
            "platform": self.game_pass_platform,
            "count": len(games),
            "titles": [game["title"] for game in games],
            "games": games,
            **extra,
        }
        reminded = extra.get("reminder_platform")
        if reminded and self.game_pass_platform == PLATFORM_ALL:
            # The same reminder also arrives on the platform's own entity; with its id
            # an automation that listens to both can send it once.
            data["platform_entity_id"] = news_entity_id(
                self.hass, self.coordinator.config_entry.entry_id, reminded
            )
        self._trigger_event(event_type, data)
        self.async_write_ha_state()
