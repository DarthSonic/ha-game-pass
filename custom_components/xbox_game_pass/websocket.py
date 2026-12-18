"""Websocket command the dashboard uses to show the details of one game."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN

COMMAND_GAME_DETAILS = f"{DOMAIN}/game_details"


@callback
def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register the commands; works before the websocket API itself is loaded."""
    websocket_api.async_register_command(hass, ws_game_details)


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
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if entry_id := msg.get("entry_id"):
        entries = [entry for entry in entries if entry.entry_id == entry_id]
    for entry in entries:
        coordinator = entry.runtime_data
        if coordinator.has_game(msg["game_id"]):
            details = await coordinator.async_game_details(msg["game_id"])
            connection.send_result(msg["id"], details)
            return
    connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown game")
