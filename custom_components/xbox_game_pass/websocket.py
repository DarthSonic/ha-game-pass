"""Websocket commands of the dashboard: details of a game and reminders."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, SOURCE_PLATFORMS
from .coordinator import ReminderError
from .notifications import async_outdated_blueprints, reminder_listeners

if TYPE_CHECKING:
    from .coordinator import GamePassCoordinator

COMMAND_GAME_DETAILS = f"{DOMAIN}/game_details"
COMMAND_SET_REMINDER = f"{DOMAIN}/set_reminder"
COMMAND_REMINDER_STATUS = f"{DOMAIN}/reminder_status"


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the commands; works before the websocket API itself is loaded."""
    websocket_api.async_register_command(hass, ws_game_details)
    websocket_api.async_register_command(hass, ws_set_reminder)
    websocket_api.async_register_command(hass, ws_reminder_status)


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
        connection.send_result(msg["id"], {"game_id": msg["game_id"], "reminders": platforms})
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
    listening = reminder_listeners(hass, coordinator.config_entry.entry_id, coordinator.platforms)
    outdated = await async_outdated_blueprints(hass)
    connection.send_result(msg["id"], {"listening": listening, "outdated": bool(outdated)})
