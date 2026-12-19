"""Event entities: one per platform, fired when the Game Pass lists change."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GamePassConfigEntry
from .const import EVENT_TYPES, PERSONAL_EVENTS, PLATFORM_ALL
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
    """Fires the news of one check: 'added', 'announced' or 'leaving' games.

    'reminder' (a watched game arrived) and 'watchlist' (a watched game leaves) are for
    games someone picked.
    """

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
        if self.game_pass_platform == PLATFORM_ALL and event_type in PERSONAL_EVENTS:
            # The same news also arrives on the entities of its platforms; with their ids
            # an automation that listens to them as well can send it once.
            entry_id = self.coordinator.config_entry.entry_id
            platforms = extra.get("reminder_platforms") or ([reminded] if reminded else [])
            ids = {p: news_entity_id(self.hass, entry_id, p) for p in platforms}
            data["platform_entities"] = {p: i for p, i in ids.items() if i}
            if reminded:
                data["platform_entity_id"] = news_entity_id(self.hass, entry_id, reminded)
        self._trigger_event(event_type, data)
        self.async_write_ha_state()
