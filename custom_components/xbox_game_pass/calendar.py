"""Calendars of arrivals and departures."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import GamePassConfigEntry
from .const import CALENDAR_TEXT
from .coordinator import Entry, GamePassCoordinator
from .entity import GamePassEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one calendar per platform."""
    coordinator = entry.runtime_data
    async_add_entities(
        GamePassCalendar(coordinator, platform) for platform in coordinator.view_platforms
    )


class GamePassCalendar(GamePassEntity, CalendarEntity):
    """Games joining and leaving Game Pass, as all-day events."""

    def __init__(self, coordinator: GamePassCoordinator, platform: str) -> None:
        """Set up the calendar."""
        super().__init__(coordinator, platform, "calendar")

    def _texts(self) -> dict[str, str]:
        language = (self.hass.config.language if self.hass else "en") or "en"
        return CALENDAR_TEXT.get(language.split("-")[0], CALENDAR_TEXT["en"])

    def _event(
        self, day: datetime, kind: str, entry: Entry, texts: dict[str, str]
    ) -> CalendarEvent:
        start: date = dt_util.as_local(day).date()
        game = entry.game
        lines = []
        if game.genres:
            lines.append(f"{texts['genres']}: {', '.join(game.genres)}")
        if entry.game_pass:
            lines.append(f"{texts['platforms']}: {', '.join(entry.game_pass)}")
        if game.description:
            lines.append(game.description)
        lines.append(f"{texts['store']}: {game.store_url(self.coordinator.locale)}")
        return CalendarEvent(
            start=start,
            end=start + timedelta(days=1),
            summary=texts[kind].format(title=game.title),
            description="\n".join(lines),
            uid=f"{self.game_pass_platform}_{game.id}_{kind}",
        )

    def _events(self) -> list[CalendarEvent]:
        view = self.view
        if view is None:
            return []
        texts = self._texts()
        events = [self._event(e.date, "added", e, texts) for e in view.new if e.date]
        events += [self._event(e.date, "coming", e, texts) for e in view.coming if e.date]
        events += [self._event(e.exit, "leaving", e, texts) for e in view.leaving if e.exit]
        events.sort(key=lambda event: (event.start, event.summary))
        return events

    @property
    def event(self) -> CalendarEvent | None:
        """The running or next event."""
        today = dt_util.now().date()
        return next((event for event in self._events() if event.end > today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Events between two times."""
        return [
            event
            for event in self._events()
            if event.start_datetime_local < end_date and event.end_datetime_local > start_date
        ]
