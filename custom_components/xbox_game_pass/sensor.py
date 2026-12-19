"""Sensors of the Xbox Game Pass integration."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from functools import partial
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

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0

# The unit of the watchlist's sensor before 0.4, when it counted reminders, in English and
# German. Its long-term statistics go on under the new unit.
OLD_REMINDER_UNITS = frozenset({"reminders", "Erinnerungen"})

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
            "cloud_only": self.coordinator.filters["cloud_only"],
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        """New data or new filters."""
        self._update_from_filters()
        super()._handle_coordinator_update()


class RemindersSensor(GamePassEntity, SensorEntity):
    """The watchlist for the dashboard: every watched game, with how it stands.

    Its key is still "reminders", the name of the list in 0.2 and 0.3, so that its
    entity id and dashboards that use it stay as they are.
    """

    _unrecorded_attributes = UNRECORDED
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: GamePassCoordinator) -> None:
        """Set up the sensor on the device of all platforms."""
        super().__init__(coordinator, PLATFORM_ALL, "reminders")

    async def async_added_to_hass(self) -> None:
        """Carry the long-term statistics of 0.3 over to the unit of the watchlist."""
        await super().async_added_to_hass()
        if "recorder" in self.hass.config.components:
            self.hass.async_create_task(self._async_keep_statistics())

    async def _async_keep_statistics(self) -> None:
        # Without this, Home Assistant reports a changed unit as a repair, and the history
        # of the count stops. Only the units of 0.3 are changed, never one set by hand.
        # Imported here: the recorder may be switched off.
        from homeassistant.components.recorder import get_instance
        from homeassistant.components.recorder.statistics import get_metadata

        unit = self.unit_of_measurement
        entity_id = self.entity_id
        try:
            instance = get_instance(self.hass)
            if not await instance.async_db_ready or not unit:
                _LOGGER.debug("No statistics to carry over for %s (unit %s)", entity_id, unit)
                return
            metadata = await instance.async_add_executor_job(
                partial(get_metadata, self.hass, statistic_ids={entity_id})
            )
            if (found := metadata.get(entity_id)) is None:
                _LOGGER.debug("No statistics yet for %s", entity_id)
                return
            old = found[1]
            if (
                old["unit_of_measurement"] in OLD_REMINDER_UNITS
                and old["unit_of_measurement"] != unit
            ):
                # A count has no unit class; the recorder wants it along with the unit.
                instance.async_update_statistics_metadata(
                    entity_id,
                    new_unit_class=old.get("unit_class"),
                    new_unit_of_measurement=unit,
                )
                _LOGGER.debug(
                    "Statistics of %s go on in %s instead of %s",
                    entity_id,
                    unit,
                    old["unit_of_measurement"],
                )
            else:
                _LOGGER.debug("Statistics of %s stay in %s", entity_id, old["unit_of_measurement"])
        except Exception:  # statistics are an extra; the sensor works without them
            _LOGGER.debug(
                "Could not carry over the statistics of %s", self.entity_id, exc_info=True
            )

    @property
    def available(self) -> bool:
        """The watchlist is known also while Microsoft cannot be reached."""
        return True

    @property
    def native_value(self) -> int:
        """How many watched games are not ticked off."""
        return sum(item.completed is None for item in self.coordinator.watchlist)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The watched games: leaving ones first, then by their next date.

        With the plan of the entry, so the dashboard knows which plan tags tell anything.
        """
        coordinator = self.coordinator
        games = []
        for item, state in coordinator.sorted_watchlist():
            data = coordinator.watch_attributes(item, state)
            if state.entry is not None and state.entry.exit is not None:
                data["days_left"] = _days_left(state.entry)
            games.append(data)
        return {"games": games, "plan": coordinator.tier}
