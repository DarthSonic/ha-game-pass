"""Diagnostics of the Xbox Game Pass integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import GamePassConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GamePassConfigEntry
) -> dict[str, Any]:
    """Counts and settings; the catalog is public, there is nothing secret."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "data": dict(entry.data),
        "options": dict(entry.options),
        "coordinator": coordinator.diagnostics(),
        "views": {
            platform: {
                "catalog": len(view.catalog_ids),
                "new": [e.game.title for e in view.new],
                "coming": [e.game.title for e in view.coming],
                "leaving": [e.game.title for e in view.leaving],
            }
            for platform, view in (data.views.items() if data else [])
        },
        "last_update_success": coordinator.last_update_success,
    }
