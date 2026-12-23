"""The dashboard that appears in the sidebar as soon as the integration is set up.

Home Assistant has no public way for an integration to bring a dashboard. This adds one to the
list it keeps in memory, next to those from YAML: it is read-only, nothing is stored, and it is
gone when the last entry is. Whoever already has a Game Pass dashboard keeps that one alone.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from homeassistant.components.frontend import (
    async_panel_exists,
    async_register_built_in_panel,
    async_remove_panel,
)
from homeassistant.components.lovelace.const import LOVELACE_DATA, MODE_YAML
from homeassistant.components.lovelace.dashboard import LovelaceConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.json import json_bytes, json_fragment

from .const import DASHBOARD_ICON, DASHBOARD_PATH, DASHBOARD_TITLE, STRATEGY_TYPE

_LOGGER = logging.getLogger(__name__)

_CONFIG = {"strategy": {"type": STRATEGY_TYPE}}
# The cards of the integration: xbox-game-pass-games, -search and -support.
_CARD_PREFIX = f"{STRATEGY_TYPE}-"


class GamePassDashboard(LovelaceConfig):
    """A dashboard that consists of the strategy; it cannot be edited."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Describe it as the list of dashboards shows it."""
        super().__init__(
            hass,
            DASHBOARD_PATH,
            {
                "id": DASHBOARD_PATH,
                "title": DASHBOARD_TITLE,
                "icon": DASHBOARD_ICON,
                "mode": MODE_YAML,
                "show_in_sidebar": True,
                "require_admin": False,
            },
        )
        # The entries (regions) that want it; it goes with the last of them.
        self.entries: set[str] = set()

    @property
    def mode(self) -> str:
        """Like a dashboard from YAML: shown, but not changed in the editor."""
        return MODE_YAML

    async def async_get_info(self) -> dict[str, Any]:
        """What the system information counts."""
        return {"mode": self.mode, "views": 0}

    async def async_load(self, force: bool) -> dict[str, Any]:
        """The configuration."""
        return _CONFIG

    async def async_json(self, force: bool) -> json_fragment:
        """The configuration as the frontend gets it."""
        return json_fragment(json_bytes(_CONFIG))


def _has_card(node: Any) -> bool:
    """Whether a card of the integration is somewhere in this part of a dashboard."""
    if isinstance(node, dict):
        kind = node.get("type")
        if isinstance(kind, str) and kind.startswith(_CARD_PREFIX):
            return True
        return any(_has_card(value) for value in node.values())
    return isinstance(node, list) and any(_has_card(value) for value in node)


def is_game_pass_dashboard(config: Any) -> bool:
    """Whether a dashboard of the user is one of Game Pass.

    It is with the strategy. "Take control" replaces the strategy by the views it made, so
    cards of the integration in two or more views count, too. In a single view they do not:
    that is a list of games someone added to a dashboard about something else.
    """
    if not isinstance(config, dict):
        return False
    strategy = config.get("strategy")
    if isinstance(strategy, dict) and strategy.get("type") == STRATEGY_TYPE:
        return True
    views = config.get("views")
    return isinstance(views, list) and sum(_has_card(view) for view in views) > 1


async def _async_user_has_one(dashboards: list[LovelaceConfig]) -> bool:
    """Whether one of these dashboards is a Game Pass dashboard."""
    for dashboard in dashboards:
        if isinstance(dashboard, GamePassDashboard):
            continue
        try:
            if is_game_pass_dashboard(await dashboard.async_load(False)):
                return True
        except Exception as err:
            # Not filled yet, broken YAML, or of another integration: not our concern.
            _LOGGER.debug("Dashboard %s could not be read: %r", dashboard.url_path, err)
    return False


async def async_show_dashboard(hass: HomeAssistant, entry_id: str) -> Callable[[], None] | None:
    """Put the dashboard into the sidebar for an entry; returns what takes it out again.

    None when there is no frontend, when the user has a Game Pass dashboard, or when the
    address is taken.
    """
    lovelace = hass.data.get(LOVELACE_DATA)
    if lovelace is None:
        return None
    dashboards = lovelace.dashboards
    if not isinstance(
        dashboards.get(DASHBOARD_PATH), GamePassDashboard
    ) and await _async_user_has_one(list(dashboards.values())):
        return None

    # From here on nothing waits: another entry may have added it while the others were read.
    dashboard = dashboards.get(DASHBOARD_PATH)
    if not isinstance(dashboard, GamePassDashboard):
        if dashboard is not None or async_panel_exists(hass, DASHBOARD_PATH):
            return None
        dashboard = GamePassDashboard(hass)
        async_register_built_in_panel(
            hass,
            "lovelace",
            sidebar_title=DASHBOARD_TITLE,
            sidebar_icon=DASHBOARD_ICON,
            frontend_url_path=DASHBOARD_PATH,
            config={"mode": MODE_YAML},
        )
        dashboards[DASHBOARD_PATH] = dashboard
    dashboard.entries.add(entry_id)

    @callback
    def remove() -> None:
        dashboard.entries.discard(entry_id)
        if not dashboard.entries and dashboards.get(DASHBOARD_PATH) is dashboard:
            del dashboards[DASHBOARD_PATH]
            async_remove_panel(hass, DASHBOARD_PATH, warn_if_unknown=False)

    return remove
