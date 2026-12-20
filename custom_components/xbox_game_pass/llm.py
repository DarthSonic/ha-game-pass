"""Tools for AI agents in Assist: the lists of Game Pass, a search, the watchlist.

An agent that uses the Assist API of Home Assistant gets these tools in every request,
as long as one entry has them switched on in its options.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, override

import probatio
from homeassistant.components.llm import LLMTools
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.llm import (
    LLM_API_ASSIST,
    LLMContext,
    Tool,
    ToolAnnotations,
    ToolInput,
    ToolResult,
)
from homeassistant.util import dt as dt_util

from .const import CONF_LLM_TOOLS, DEFAULT_LLM_TOOLS, DOMAIN, PLATFORM_ALL
from .coordinator import ReminderError
from .search import DEFAULT_GAMES, LISTS, MAX_GAMES, MAX_QUERY, list_games, search_game
from .watchlist import find_game, similar_games

if TYPE_CHECKING:
    from .coordinator import GamePassCoordinator

NOT_READY = "Xbox Game Pass is not set up or not loaded yet."
# A title as the agent passes it: no game has a longer one.
TITLE = probatio.All(cv.string, probatio.Length(min=1, max=MAX_QUERY))

READ_ONLY = ToolAnnotations(read_only=True, destructive=False, idempotent=True, open_world=False)
# Putting a game on the watchlist twice leaves one entry, and nothing is taken away.
ADDS = ToolAnnotations(destructive=False, idempotent=True, open_world=False)


def _local_dates(value: Any) -> Any:
    """The answer with every date as the local calendar day, as the dashboard shows it.

    The stored times are UTC; a model reading them could name the day before.
    """
    if isinstance(value, dict):
        return {key: _local_dates(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_local_dates(item) for item in value]
    if isinstance(value, str) and len(value) > 10 and value[10:11] == "T":
        parsed = dt_util.parse_datetime(value)
        if isinstance(parsed, datetime):
            return dt_util.as_local(parsed).date().isoformat()
    return value


class _GamePassTool(Tool):
    """A tool that answers from one entry of the integration."""

    integration = DOMAIN

    def __init__(self, entry_id: str) -> None:
        """Remember the entry; it is looked up at each call, it may be gone by then."""
        self._entry_id = entry_id

    def _coordinator(self, hass: HomeAssistant) -> GamePassCoordinator | None:
        entry = hass.config_entries.async_get_entry(self._entry_id)
        if entry is None or entry not in hass.config_entries.async_loaded_entries(DOMAIN):
            return None
        coordinator: GamePassCoordinator = entry.runtime_data
        return coordinator if coordinator.data is not None else None


class GetGamesTool(_GamePassTool):
    """The games that are new, coming or leaving."""

    name = f"{DOMAIN}__get_games"
    title = "Get Game Pass games"
    description = (
        "Lists Xbox Game Pass games for the user's plan and platforms: the ones added "
        "lately (new), the ones announced (coming) or the ones leaving soon (leaving), "
        "with dates, platforms and the plan each needs. Use it for questions like "
        "'What's new on Game Pass?' or 'Which games leave Game Pass soon?'. total is the "
        "number of games in the list, games the first of them."
    )
    annotations = READ_ONLY

    def __init__(self, entry_id: str, platforms: list[str]) -> None:
        """The parameters offer the platforms the entry shows."""
        super().__init__(entry_id)
        self.parameters = probatio.Schema(
            {
                probatio.Required("list"): probatio.In(LISTS),
                probatio.Optional(
                    "platform",
                    description="Only this platform; 'all' combines the user's platforms",
                    default=PLATFORM_ALL,
                ): probatio.In(platforms),
                probatio.Optional(
                    "limit", description="How many games to return", default=DEFAULT_GAMES
                ): probatio.All(probatio.Coerce(int), probatio.Range(min=1, max=MAX_GAMES)),
            }
        )

    @override
    async def async_call(
        self, hass: HomeAssistant, tool_input: ToolInput, llm_context: LLMContext
    ) -> ToolResult:
        """Answer from the lists of the entry."""
        args = self.parameters(tool_input.tool_args)
        coordinator = self._coordinator(hass)
        if coordinator is None:
            return ToolResult(data={"error": NOT_READY}, error=True)
        if args["platform"] not in coordinator.view_platforms:
            return ToolResult(
                data={"error": f"The platform {args['platform']} is not chosen."}, error=True
            )
        result = list_games(coordinator, args["list"], args["platform"], args["limit"])
        return ToolResult(data=_local_dates(result))


class SearchTool(_GamePassTool):
    """Whether a game is on Game Pass."""

    name = f"{DOMAIN}__search"
    title = "Search a Game Pass game"
    description = (
        "Finds out whether a game is on Xbox Game Pass, coming to it or leaving it "
        "(status available, coming, leaving or gone), on which platforms and with which "
        "plan. Use it for questions like 'Is Starfield on Game Pass?'. found is false "
        "when no single game has this title: then matches lists up to five games whose "
        "titles fit, each with its own status (available means it is on Game Pass now). "
        "Tell the user which of them are on Game Pass and ask which one they mean. Only "
        "with no matches at all is there no such game on Game Pass."
    )
    annotations = READ_ONLY
    parameters = probatio.Schema(
        {probatio.Required("title", description="The title of the game"): TITLE}
    )

    @override
    async def async_call(
        self, hass: HomeAssistant, tool_input: ToolInput, llm_context: LLMContext
    ) -> ToolResult:
        """Search the games of the entry."""
        args = self.parameters(tool_input.tool_args)
        coordinator = self._coordinator(hass)
        if coordinator is None:
            return ToolResult(data={"error": NOT_READY}, error=True)
        result = search_game(coordinator, args["title"], with_status=True)
        return ToolResult(data=_local_dates(result))


class WatchTool(_GamePassTool):
    """Put a game on the watchlist, with a reminder of its arrival if it is announced."""

    name = f"{DOMAIN}__watch"
    title = "Watch a Game Pass game"
    description = (
        "Puts a game on the user's Game Pass watchlist. The user is then reminded when "
        "the game arrives on Game Pass (if it is announced) and before it leaves. Use it "
        "when the user asks to be reminded of a game or to watch it."
    )
    annotations = ADDS
    parameters = probatio.Schema(
        {probatio.Required("title", description="The title of the game"): TITLE}
    )

    @override
    async def async_call(
        self, hass: HomeAssistant, tool_input: ToolInput, llm_context: LLMContext
    ) -> ToolResult:
        """Watch the game of the title."""
        args = self.parameters(tool_input.tool_args)
        coordinator = self._coordinator(hass)
        if coordinator is None:
            return ToolResult(data={"error": NOT_READY}, error=True)
        games = coordinator.known_games()
        game = find_game(args["title"], games)
        if game is None:
            similar = similar_games(args["title"], games)
            return ToolResult(
                data={
                    "error": "No single game of this title is on Game Pass.",
                    "matches": [g.title for g in similar[:5]],
                },
                error=True,
            )
        try:
            await coordinator.async_set_watch(game.id, True)
            arrival: list[str] = []
            for platform in coordinator.platforms:
                if coordinator.is_coming(game.id, platform):
                    arrival = await coordinator.async_set_reminder(game.id, platform, True)
        except ReminderError as err:
            return ToolResult(
                data={"error": f"The game cannot be watched ({err.code})."}, error=True
            )
        return ToolResult(data={"watched": True, "title": game.title, "arrival_reminders": arrival})


def _entry_with_tools(hass: HomeAssistant) -> ConfigEntry | None:
    """The first loaded entry that has the tools switched on."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        if entry.options.get(CONF_LLM_TOOLS, DEFAULT_LLM_TOOLS):
            return entry
    return None


@callback
def async_get_tools(hass: HomeAssistant, llm_context: LLMContext, api_id: str) -> LLMTools | None:
    """The Game Pass tools for the Assist API, unless no entry offers them."""
    if api_id != LLM_API_ASSIST:
        return None
    entry = _entry_with_tools(hass)
    if entry is None:
        return None
    coordinator: GamePassCoordinator = entry.runtime_data
    return LLMTools(
        tools=[
            GetGamesTool(entry.entry_id, coordinator.view_platforms),
            SearchTool(entry.entry_id),
            WatchTool(entry.entry_id),
        ]
    )
