"""Diagnostics of the Xbox Game Pass integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import GamePassConfigEntry
from .coordinator import GamePassCoordinator


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GamePassConfigEntry
) -> dict[str, Any]:
    """Settings, how the setup went, and counts; the catalog is public, there is nothing secret.

    Also for an entry whose setup failed, when the reason is what helps most: Home Assistant
    sets runtime_data only once the setup succeeded, and removes it on unload.
    """
    diagnostics: dict[str, Any] = {
        "data": dict(entry.data),
        "options": dict(entry.options),
        "setup": {"state": entry.state.value, "reason": entry.reason},
    }
    coordinator: GamePassCoordinator | None = getattr(entry, "runtime_data", None)
    if coordinator is None:
        return diagnostics
    data = coordinator.data
    diagnostics.update(
        {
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
    )
    return diagnostics
