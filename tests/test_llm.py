"""The tools for AI agents, as the Assist API of Home Assistant hands them to an agent."""

from __future__ import annotations

import logging
import re

import probatio
import pytest
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import llm
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.xbox_game_pass import llm as game_pass_llm
from custom_components.xbox_game_pass.search import MAX_QUERY, search_game

from .conftest import FakeCatalog, make_entry
from .test_init import setup
from .test_reminders import ARMATUS
from .test_watchlist import HOUSE_FLIPPER

TOOLS = ["xbox_game_pass__get_games", "xbox_game_pass__search", "xbox_game_pass__watch"]
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def context() -> llm.LLMContext:
    """A request of a conversation agent."""
    return llm.LLMContext(
        platform="test",
        context=Context(),
        language="en",
        assistant="conversation",
        device_id=None,
    )


async def assist_api(hass: HomeAssistant) -> llm.APIInstance:
    """The Assist API as an agent gets it."""
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "llm", {})
    return await llm.async_get_api(hass, llm.LLM_API_ASSIST, context())


async def call(api: llm.APIInstance, name: str, **args: object) -> llm.ToolResult:
    """Call one tool through the API."""
    return await api.async_call_tool(llm.ToolInput(tool_name=name, tool_args=args))


async def test_tools_in_the_assist_api(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The three tools, named and tagged as Home Assistant asks, read-only where they read."""
    await setup(hass, entry)
    api = await assist_api(hass)
    tools = {tool.name: tool for tool in api.tools if tool.name.startswith("xbox_game_pass")}
    assert sorted(tools) == TOOLS
    assert all(tool.integration == "xbox_game_pass" for tool in tools.values())
    assert tools["xbox_game_pass__get_games"].annotations.read_only
    assert tools["xbox_game_pass__search"].annotations.read_only
    assert not tools["xbox_game_pass__watch"].annotations.read_only
    assert not tools["xbox_game_pass__watch"].annotations.destructive
    # No report about unprefixed or untagged tools.
    reports = [r.getMessage() for r in caplog.records if "LLM tool" in r.getMessage()]
    assert reports == []
    assert [r for r in caplog.records if r.levelno >= logging.WARNING and "llm" in r.name] == []


async def test_get_games_tool(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A list with local calendar days, and a platform that is not chosen."""
    await setup(hass, entry)
    api = await assist_api(hass)
    result = await call(api, "xbox_game_pass__get_games", list="coming", limit=3)
    assert not result.error
    assert result.data["list"] == "coming"
    assert len(result.data["games"]) == 3
    armatus = result.data["games"][0]
    assert armatus["id"] == ARMATUS
    assert armatus["date"] == "2027-01-07"
    assert all(DAY.match(g["date"]) for g in result.data["games"] if g["date"])

    leaving = await call(api, "xbox_game_pass__get_games", list="leaving")
    house = next(g for g in leaving.data["games"] if g["id"] == HOUSE_FLIPPER)
    assert DAY.match(house["exit"])

    with pytest.raises(Exception, match="value must be one of"):
        await call(api, "xbox_game_pass__get_games", list="coming", platform="ubisoft")


async def test_search_tool(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Found with its state, or the titles that fit."""
    await setup(hass, entry)
    api = await assist_api(hass)
    house = await call(api, "xbox_game_pass__search", title="House Flipper")
    assert house.data["found"] is True
    assert house.data["status"] == "leaving"
    assert DAY.match(house.data["exit"])
    bioshock = await call(api, "xbox_game_pass__search", title="BioShock")
    assert bioshock.data["found"] is False
    # Each match says whether it is on Game Pass: found False alone reads as "not there".
    matches = bioshock.data["matches"]
    assert matches
    assert all(m["title"].startswith("BioShock") for m in matches)
    assert {m["status"] for m in matches} <= {"available", "leaving", "coming", "gone"}
    assert any(m["status"] == "available" for m in matches)
    # The action keeps the plain titles the Assist blueprint speaks.
    plain = search_game(entry.runtime_data, "BioShock")
    assert plain["matches"] == [m["title"] for m in matches]


async def test_titles_of_the_tools_are_limited(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A title the agent passes has at most 100 characters; the schema says so to the model."""
    await setup(hass, entry)
    api = await assist_api(hass)
    for name in ("xbox_game_pass__search", "xbox_game_pass__watch"):
        tool = next(t for t in api.tools if t.name == name)
        schema = probatio.to_openapi(tool.parameters, custom_serializer=api.custom_serializer)
        assert schema["properties"]["title"]["type"] == "string"
        assert schema["properties"]["title"]["maxLength"] == MAX_QUERY
        with pytest.raises(Exception, match="at most"):
            await call(api, name, title="x" * (MAX_QUERY + 1))
    # Nothing came on the watchlist.
    assert entry.runtime_data.watchlist == []


async def test_watch_tool(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """An announced game goes on the watchlist with a reminder of its arrival."""
    await setup(hass, entry)
    api = await assist_api(hass)
    result = await call(api, "xbox_game_pass__watch", title="Armatus")
    assert not result.error
    assert result.data["watched"] is True
    assert result.data["title"] == "Armatus"
    assert result.data["arrival_reminders"] == ["console", "pc"]
    coordinator = entry.runtime_data
    item = coordinator.watch_item(ARMATUS)
    assert item is not None
    assert item.arrival == ["console", "pc"]

    # A game that is there only goes on the list.
    house = await call(api, "xbox_game_pass__watch", title="House Flipper")
    assert house.data["arrival_reminders"] == []
    assert coordinator.watch_item(HOUSE_FLIPPER) is not None

    unknown = await call(api, "xbox_game_pass__watch", title="The Legend of Zelda")
    assert unknown.error
    assert unknown.data["matches"] == []


async def test_tools_switched_off(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Switched off in the options, the tools stay out of every request."""
    await setup(hass, make_entry(llm_tools=False))
    api = await assist_api(hass)
    assert not [tool for tool in api.tools if tool.name.startswith("xbox_game_pass")]


async def test_tools_only_for_assist(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Another API gets none; an unloaded entry answers with an error."""
    await setup(hass, entry)
    assert game_pass_llm.async_get_tools(hass, context(), "other") is None
    api = await assist_api(hass)
    await hass.config_entries.async_unload(entry.entry_id)
    result = await call(api, "xbox_game_pass__search", title="Armatus")
    assert result.error
    assert result.data == {"error": "Xbox Game Pass is not set up or not loaded yet."}
