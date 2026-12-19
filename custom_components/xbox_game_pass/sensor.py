"""Sensors of the Xbox Game Pass integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import GamePassConfigEntry
from .const import PLATFORM_ALL, PLATFORM_CONSOLE, PLATFORM_PC, SOURCE_PLATFORMS
from .coordinator import Entry, GamePassCoordinator, PlatformView
from .entity import GamePassEntity

PARALLEL_UPDATES = 0

# Long game lists stay out of the recorder database.
UNRECORDED = frozenset({"games"})


def _days_left(entry: Entry) -> int | None:
    if entry.exit is None:
        return None
    return max((dt_util.as_local(entry.exit).date() - dt_util.now().date()).days, 0)


def _first(entries: list[Entry], attr: str) -> Entry | None:
    return next((e for e in entries if getattr(e, attr) is not None), None)


@dataclass(frozen=True, kw_only=True)
class GamePassSensorDescription(SensorEntityDescription):
    """Describes a Game Pass sensor."""

    value_fn: Callable[[PlatformView, GamePassCoordinator], Any]
    attr_fn: Callable[[PlatformView, GamePassCoordinator], dict[str, Any]] | None = None
    platforms: tuple[str, ...] = (*SOURCE_PLATFORMS, PLATFORM_ALL)


def _games(entries: list[Entry], coordinator: GamePassCoordinator, **extra: Any) -> dict[str, Any]:
    games = []
    for entry in entries:
        data = coordinator.attributes(entry)
        if entry.exit is not None:
            data["days_left"] = _days_left(entry)
        games.append(data)
    return {"games": games, **extra}


def _next_attrs(entry: Entry | None, coordinator: GamePassCoordinator) -> dict[str, Any]:
    if entry is None:
        return {}
    data = coordinator.attributes(entry)
    return {
        "title": data["title"],
        "image": data["image"],
        "url": data["url"],
        "game_pass": data.get("game_pass"),
        "days_left": _days_left(entry),
    }


def _value(view: PlatformView) -> float | None:
    prices = [e.game.price for e in view.new if e.game.price]
    return round(sum(prices), 2) if prices else 0.0


SENSORS: tuple[GamePassSensorDescription, ...] = (
    GamePassSensorDescription(
        key="new_games",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda view, _: len(view.new),
        attr_fn=lambda view, c: _games(view.new, c, window_weeks=c.window_weeks),
    ),
    GamePassSensorDescription(
        key="coming_soon",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda view, _: len(view.coming),
        attr_fn=lambda view, c: _games(view.coming, c),
    ),
    GamePassSensorDescription(
        key="leaving_soon",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda view, _: len(view.leaving),
        attr_fn=lambda view, c: _games(view.leaving, c),
    ),
    GamePassSensorDescription(
        key="next_arrival",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda view, _: e.date if (e := _first(view.coming, "date")) else None,
        attr_fn=lambda view, c: _next_attrs(_first(view.coming, "date"), c),
    ),
    GamePassSensorDescription(
        key="next_departure",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda view, _: e.exit if (e := _first(view.leaving, "exit")) else None,
        attr_fn=lambda view, c: _next_attrs(_first(view.leaving, "exit"), c),
    ),
    GamePassSensorDescription(
        key="popular",
        value_fn=lambda view, _: view.popular[0].game.title if view.popular else None,
        attr_fn=lambda view, c: _games(view.popular, c),
        platforms=(PLATFORM_CONSOLE, PLATFORM_PC),
    ),
    GamePassSensorDescription(
        key="catalog_size",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda view, _: len(view.catalog_ids),
    ),
    GamePassSensorDescription(
        key="new_games_value",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=0,
        value_fn=lambda view, _: _value(view),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GamePassConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        GamePassSensor(coordinator, platform, description)
        for platform in coordinator.view_platforms
        for description in SENSORS
        if platform in description.platforms
    ]
    entities.append(RecommendationsSensor(coordinator))
    entities.append(RemindersSensor(coordinator))
    async_add_entities(entities)


class GamePassSensor(GamePassEntity, SensorEntity):
    """A sensor of one platform."""

    entity_description: GamePassSensorDescription
    _unrecorded_attributes = UNRECORDED

    def __init__(
        self,
        coordinator: GamePassCoordinator,
        platform: str,
        description: GamePassSensorDescription,
    ) -> None:
        """Set up the sensor."""
        super().__init__(coordinator, platform, description.key)
        self.entity_description = description
        if description.device_class == SensorDeviceClass.MONETARY:
            self._attr_native_unit_of_measurement = (
                coordinator.data.currency if coordinator.data else None
            ) or coordinator.hass.config.currency

    @property
    def native_value(self) -> str | int | float | datetime | None:
        """The state."""
        view = self.view
        if view is None:
            return None
        return self.entity_description.value_fn(view, self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The games behind the state."""
        view = self.view
        if view is None or self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(view, self.coordinator)


class RecommendationsSensor(GamePassEntity, SensorEntity):
    """Catalog games that match the filter entities."""

    _unrecorded_attributes = UNRECORDED
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the sensor on the device of all platforms."""
        super().__init__(coordinator, PLATFORM_ALL, "recommendations")
        self._update_from_filters()

    def _update_from_filters(self) -> None:
        if self.coordinator.data is None:
            self._attr_native_value = None
            self._attr_extra_state_attributes = {}
            return
        count, entries = self.coordinator.recommendations()
        self._attr_native_value = count
        self._attr_extra_state_attributes = {
            "games": [self.coordinator.attributes(e) for e in entries],
            "genre": self.coordinator.filters["genre"],
            "platform": self.coordinator.filters["platform"],
            "min_rating": self.coordinator.filters["min_rating"],
            "cloud_only": self.coordinator.filters["cloud_only"],
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        """New data or new filters."""
        self._update_from_filters()
        super()._handle_coordinator_update()


class RemindersSensor(GamePassEntity, SensorEntity):
    """The games someone wants to be reminded of, with the platforms of each."""

    _unrecorded_attributes = UNRECORDED
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the sensor on the device of all platforms."""
        super().__init__(coordinator, PLATFORM_ALL, "reminders")

    @property
    def available(self) -> bool:
        """Reminders are known also while Microsoft cannot be reached."""
        return True

    @property
    def native_value(self) -> int:
        """How many reminders wait, one per game and platform."""
        return len(self.coordinator.reminders)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The reminded games, the next arrival first."""
        coordinator = self.coordinator
        coming: dict[str, Entry] = {}
        if coordinator.data is not None:
            coming = {e.game.id: e for e in coordinator.data.views[PLATFORM_ALL].coming}
        games: dict[str, dict[str, Any]] = {}
        order: dict[str, tuple[int, float, str]] = {}
        for reminder in coordinator.reminders:
            if reminder.game_id in games:
                continue
            platforms = coordinator.reminded_platforms(reminder.game_id)
            entry = coming.get(reminder.game_id)
            game = coordinator.data.games.get(reminder.game_id) if coordinator.data else None
            if entry is not None:
                data = coordinator.attributes(entry)
                dates = [
                    d
                    for p in platforms
                    if (d := entry.game.entry_date(p, coordinator.tier)) is not None
                ]
                if dates:
                    data["date"] = min(dates).isoformat()
            elif game is not None:
                data = game.as_attribute(coordinator.locale, game_pass=[], tier=coordinator.tier)
                data["not_coming"] = True
            else:
                data = {
                    "id": reminder.game_id,
                    "title": reminder.title,
                    "image": reminder.image,
                    "url": reminder.url,
                    "date": None,
                    "game_pass": [],
                    "not_coming": True,
                }
            data["reminders"] = platforms
            games[reminder.game_id] = data
            when = dt_util.parse_datetime(data["date"]) if data.get("date") else None
            rank = 0 if when else (2 if data.get("date_tba") or data.get("not_coming") else 1)
            order[reminder.game_id] = (
                rank,
                when.timestamp() if when else 0.0,
                str(data["title"]).casefold(),
            )
        ordered = sorted(games.values(), key=lambda g: order[g["id"]])
        return {"games": ordered}
