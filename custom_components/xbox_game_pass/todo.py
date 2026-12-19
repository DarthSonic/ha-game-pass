"""The watchlist as a to-do list: tick games off, take them off, add them by title."""

from __future__ import annotations

from datetime import date, datetime

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import GamePassConfigEntry
from .const import DOMAIN, PLATFORM_ALL, SOURCE_PLATFORMS, WATCH_TEXT, WATCHLIST_KEY
from .coordinator import GamePassCoordinator, ReminderError, WatchState
from .entity import GamePassEntity
from .watchlist import (
    SOURCE_INSTALLED,
    STATUS_AVAILABLE,
    STATUS_COMING,
    STATUS_GONE,
    STATUS_LEAVING,
    WatchItem,
)

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the watchlist."""
    async_add_entities([WatchlistTodo(entry.runtime_data)])


def _local_date(value: datetime | None) -> date | None:
    return dt_util.as_local(value).date() if value is not None else None


class WatchlistTodo(GamePassEntity, TodoListEntity):
    """The watched games as a to-do list.

    Each game is one item: its title, the date that matters (arrival or departure) and
    a line on how it stands. A typed title is looked up in the chosen catalogs.
    """

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the list on the device of all platforms."""
        super().__init__(coordinator, PLATFORM_ALL, WATCHLIST_KEY)

    @property
    def available(self) -> bool:
        """The watchlist is known also while Microsoft cannot be reached."""
        return True

    @property
    def todo_items(self) -> list[TodoItem]:
        """The watched games, leaving ones first."""
        return [
            TodoItem(
                summary=item.title,
                uid=item.game_id,
                status=(
                    TodoItemStatus.COMPLETED
                    if item.completed is not None
                    else TodoItemStatus.NEEDS_ACTION
                ),
                due=_local_date(state.due),
                description=self._description(item, state),
                completed=item.completed,
            )
            for item, state in self.coordinator.sorted_watchlist()
        ]

    def _texts(self) -> dict[str, str]:
        language = (self.hass.config.language if self.hass else "en") or "en"
        return WATCH_TEXT.get(language.split("-")[0], WATCH_TEXT["en"])

    def _description(self, item: WatchItem, state: WatchState) -> str:
        texts = self._texts()
        entry = state.entry
        day = _local_date(state.due)
        when = day.strftime(texts["date"]) if day else None
        if state.status == STATUS_COMING:
            parts = [texts["coming"].format(date=when) if when else texts["coming_tba"]]
        elif state.status == STATUS_LEAVING:
            parts = [texts["leaving"].format(date=when) if when else texts["leaving_soon"]]
        elif state.status == STATUS_AVAILABLE:
            parts = [texts["available"]]
        else:
            parts = [texts["gone"]]
        if entry is not None and entry.game_pass:
            parts.append(", ".join(texts[p] for p in SOURCE_PLATFORMS if p in entry.game_pass))
        if state.status == STATUS_GONE and entry is not None and entry.game.price_formatted:
            parts.append(texts["price"].format(price=entry.game.price_formatted))
        if item.source == SOURCE_INSTALLED:
            parts.append(texts["installed"])
        return " · ".join(parts)

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Put the game of a typed title on the watchlist."""
        title = (item.summary or "").strip()
        try:
            await self.coordinator.async_add_watch_by_title(title)
        except ReminderError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="watch_no_match",
                translation_placeholders={"title": title},
            ) from err

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Tick a game off or take it up again; its title stays the game's."""
        watched = self.coordinator.watch_item(item.uid or "")
        if watched is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="watch_unknown_item"
            )
        if item.summary is not None and item.summary.strip() != watched.title:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="watch_rename")
        if item.status is not None:
            await self.coordinator.async_complete_watch(
                watched.game_id, item.status == TodoItemStatus.COMPLETED
            )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Take games off the watchlist."""
        await self.coordinator.async_remove_watch(uids)
