"""Websocket commands of the dashboard: details of a game, the watchlist, reminders,
the pages of the recommendations and the search page.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, EVENT_WATCHLIST, SOURCE_PLATFORMS
from .coordinator import RECOMMENDATIONS_LIMIT, ReminderError
from .notifications import async_outdated_blueprints, reminder_listeners
from .search import DEFAULT_SORT, MAX_QUERY, SEARCH_GROUPS, SORTS, catalog_search

if TYPE_CHECKING:
    from .coordinator import GamePassCoordinator

COMMAND_GAME_DETAILS = f"{DOMAIN}/game_details"
COMMAND_SET_REMINDER = f"{DOMAIN}/set_reminder"
COMMAND_SET_WATCH = f"{DOMAIN}/set_watch"
COMMAND_REMINDER_STATUS = f"{DOMAIN}/reminder_status"
COMMAND_RECOMMENDATIONS = f"{DOMAIN}/recommendations"
COMMAND_SEARCH_CATALOG = f"{DOMAIN}/search_catalog"
# Most games of one page of recommendations or of the search.
MAX_PAGE = 50
SEARCH_PAGE = 20
# Most values chosen in one filter of the search, and their length.
MAX_VALUES = 100
MAX_VALUE = 200


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the commands; works before the websocket API itself is loaded."""
    websocket_api.async_register_command(hass, ws_game_details)
    websocket_api.async_register_command(hass, ws_set_reminder)
    websocket_api.async_register_command(hass, ws_set_watch)
    websocket_api.async_register_command(hass, ws_reminder_status)
    websocket_api.async_register_command(hass, ws_recommendations)
    websocket_api.async_register_command(hass, ws_search_catalog)


def _coordinators(hass: HomeAssistant, msg: dict[str, Any]) -> list[GamePassCoordinator]:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if entry_id := msg.get("entry_id"):
        entries = [entry for entry in entries if entry.entry_id == entry_id]
    return [entry.runtime_data for entry in entries]


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_GAME_DETAILS,
        probatio.Required("game_id"): str,
        probatio.Optional("entry_id"): str,
    }
)
@websocket_api.async_response
async def ws_game_details(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the full description, screenshots and trailers of a game."""
    for coordinator in _coordinators(hass, msg):
        if coordinator.has_game(msg["game_id"]):
            details = await coordinator.async_game_details(msg["game_id"])
            connection.send_result(msg["id"], details)
            return
    connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown game")


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SET_REMINDER,
        probatio.Required("game_id"): str,
        probatio.Required("platform"): probatio.In(SOURCE_PLATFORMS),
        probatio.Required("enabled"): bool,
        probatio.Optional("entry_id"): str,
    }
)
@websocket_api.async_response
async def ws_set_reminder(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add or remove the reminder of a game on one platform."""
    for coordinator in _coordinators(hass, msg):
        # A reminder can be removed also when the game itself is no longer known.
        if not coordinator.has_game(msg["game_id"]) and not coordinator.reminded_platforms(
            msg["game_id"]
        ):
            continue
        try:
            platforms = await coordinator.async_set_reminder(
                msg["game_id"], msg["platform"], msg["enabled"]
            )
        except ReminderError as err:
            connection.send_error(msg["id"], err.code, str(err))
            return
        connection.send_result(
            msg["id"],
            {
                "game_id": msg["game_id"],
                "reminders": platforms,
                "watched": coordinator.watch_item(msg["game_id"]) is not None,
            },
        )
        return
    connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown game")


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_REMINDER_STATUS,
        probatio.Optional("entry_id"): str,
    }
)
@websocket_api.async_response
async def ws_reminder_status(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Which platforms have an automation that sends reminders, and old blueprints."""
    coordinators = _coordinators(hass, msg)
    if not coordinators:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No Game Pass entry")
        return
    coordinator = coordinators[0]
    entry_id = coordinator.config_entry.entry_id
    listening = reminder_listeners(hass, entry_id, coordinator.platforms)
    watching = reminder_listeners(hass, entry_id, coordinator.platforms, EVENT_WATCHLIST)
    outdated = await async_outdated_blueprints(hass)
    connection.send_result(
        msg["id"],
        {
            "listening": listening,
            "watchlist": watching,
            "watch_days": coordinator.watch_days,
            "outdated": bool(outdated),
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_RECOMMENDATIONS,
        probatio.Required("offset"): probatio.All(int, probatio.Range(min=0)),
        probatio.Optional("limit", default=RECOMMENDATIONS_LIMIT): probatio.All(
            int, probatio.Range(min=1, max=MAX_PAGE)
        ),
        probatio.Optional("entry_id"): str,
    }
)
@callback
def ws_recommendations(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One page of the recommendations, for the filters as they are set now.

    The sensor holds the first page; the dashboard pages through the others with this.
    """
    coordinators = _coordinators(hass, msg)
    if not coordinators:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No Game Pass entry")
        return
    coordinator = coordinators[0]
    total, entries = coordinator.recommendations(msg["offset"], msg["limit"])
    connection.send_result(
        msg["id"],
        {
            "total": total,
            "offset": msg["offset"],
            "games": [coordinator.attributes(e) for e in entries],
        },
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SEARCH_CATALOG,
        probatio.Optional("query", default=""): probatio.All(str, probatio.Length(max=MAX_QUERY)),
        probatio.Optional("filters", default={}): {
            probatio.Optional(group): probatio.All(
                [probatio.All(str, probatio.Length(max=MAX_VALUE))],
                probatio.Length(max=MAX_VALUES),
            )
            for group in SEARCH_GROUPS
        },
        probatio.Optional("sort", default=DEFAULT_SORT): probatio.In(SORTS),
        probatio.Optional("offset", default=0): probatio.All(int, probatio.Range(min=0)),
        probatio.Optional("limit", default=SEARCH_PAGE): probatio.All(
            int, probatio.Range(min=1, max=MAX_PAGE)
        ),
        probatio.Optional("facets", default=True): bool,
        probatio.Optional("entry_id"): str,
    }
)
@callback
def ws_search_catalog(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """One page of the search page's games, and the values of its filters with counts."""
    coordinators = _coordinators(hass, msg)
    if not coordinators:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "No Game Pass entry")
        return
    connection.send_result(
        msg["id"],
        catalog_search(
            coordinators[0],
            msg["query"],
            msg["filters"],
            msg["sort"],
            msg["offset"],
            msg["limit"],
            msg["facets"],
        ),
    )


@websocket_api.websocket_command(
    {
        probatio.Required("type"): COMMAND_SET_WATCH,
        probatio.Required("game_id"): str,
        probatio.Required("enabled"): bool,
        probatio.Optional("entry_id"): str,
    }
)
@websocket_api.async_response
async def ws_set_watch(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Put a game on the watchlist or take it off."""
    game_id = msg["game_id"]
    for coordinator in _coordinators(hass, msg):
        # A game can be taken off also when it is no longer known.
        if not coordinator.has_game(game_id) and coordinator.watch_item(game_id) is None:
            continue
        try:
            item = await coordinator.async_set_watch(game_id, msg["enabled"])
        except ReminderError as err:
            connection.send_error(msg["id"], err.code, str(err))
            return
        connection.send_result(
            msg["id"],
            {
                "game_id": game_id,
                "watched": item is not None,
                "reminders": coordinator.reminded_platforms(game_id),
            },
        )
        return
    connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown game")
