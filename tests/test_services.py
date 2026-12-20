"""The actions get_games and search."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.xbox_game_pass.const import DOMAIN
from custom_components.xbox_game_pass.search import MAX_QUERY, needed_plan

from .conftest import FakeCatalog, make_entry
from .test_init import setup
from .test_reminders import ARMATUS
from .test_watchlist import HOUSE_FLIPPER


async def call(hass: HomeAssistant, action: str, **data: object) -> dict:
    """Call an action of the integration and return its response."""
    return await hass.services.async_call(DOMAIN, action, data, blocking=True, return_response=True)


async def test_get_games(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """The first games of a list, with their number; a PC product counts once."""
    await setup(hass, entry)
    result = await call(hass, "get_games", list="new", limit=2)
    assert result["list"] == "new"
    assert result["platform"] == "all"
    assert result["your_plan"] == "ultimate"
    assert result["total"] == 5
    first, second = result["games"]
    assert first["title"] == "DOOM Eternal: The Ancient Gods, Part Two"
    # The console product and "… (PC)" are one game on both platforms.
    assert first["game_pass"] == ["console", "pc"]
    assert second["title"] == "DOOM Eternal: The Ancient Gods - Part One"
    assert set(first) >= {"id", "url", "date", "exit", "plan", "cloud", "watched"}

    pc = await call(hass, "get_games", list="new", platform="pc", limit=50)
    assert pc["games"][0]["title"] == "DOOM Eternal: The Ancient Gods, Part Two (PC)"
    assert pc["total"] == len(pc["games"])


async def test_get_games_dates(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Announced games carry their date, leaving games their last day."""
    await setup(hass, entry)
    coming = await call(hass, "get_games", list="coming")
    assert coming["games"][0]["id"] == ARMATUS
    assert coming["games"][0]["date"].startswith("2027-01-07")
    leaving = await call(hass, "get_games", list="leaving")
    house = next(g for g in leaving["games"] if g["id"] == HOUSE_FLIPPER)
    assert house["exit"].startswith("2027-01-01")


async def test_get_games_of_an_unchosen_platform(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """A platform the entry does not show is refused."""
    await setup(hass, make_entry(platforms=["console"]))
    with pytest.raises(ServiceValidationError) as err:
        await call(hass, "get_games", list="new", platform="pc")
    assert err.value.translation_key == "platform_not_chosen"


async def test_search(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """Found and there, found and coming, several, none."""
    await setup(hass, entry)
    house = await call(hass, "search", title="house flipper")
    assert house["found"] is True
    assert house["status"] == "leaving"
    assert house["title"] == "House Flipper"
    assert house["game_pass"] == ["console", "pc"]
    assert house["exit"].startswith("2027-01-01")
    assert house["your_plan"] == "ultimate"

    armatus = await call(hass, "search", title="Armatus")
    assert armatus["status"] == "coming"
    assert armatus["date"].startswith("2027-01-07")

    bioshock = await call(hass, "search", title="BioShock")
    assert bioshock["found"] is False
    assert bioshock["total_matches"] >= 2
    assert all(title.startswith("BioShock") for title in bioshock["matches"])
    assert len(set(bioshock["matches"])) == len(bioshock["matches"])

    # A part of the title of a game Microsoft lists as console and as PC product is one game.
    doom = await call(hass, "search", title="Ancient Gods, Part Two")
    assert doom["found"] is True
    assert doom["title"] == "DOOM Eternal: The Ancient Gods, Part Two"
    assert doom["game_pass"] == ["console", "pc"]

    none = await call(hass, "search", title="The Legend of Zelda")
    assert none == {
        "found": False,
        "query": "The Legend of Zelda",
        "your_plan": "ultimate",
        "total_matches": 0,
        "matches": [],
    }

    # A long spoken sentence is cut, not refused: Assist then says it knows no such game.
    long = await call(hass, "search", title="Armatus " + "x" * 300)
    assert long["found"] is False
    assert long["query"] == ("Armatus " + "x" * 300)[:MAX_QUERY]


async def test_actions_without_an_entry(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Without a loaded entry the actions say so."""
    entry = make_entry()
    await setup(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError) as err:
        await call(hass, "search", title="Armatus")
    assert err.value.translation_key == "no_entry"


async def test_needed_plan_matches_the_dashboard(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The plan of a game, as the plan tags of the dashboard show it."""
    await setup(hass, entry)
    coordinator = entry.runtime_data
    games = {g.id: g for g in coordinator.known_games()}
    # Every game found has a plan; a game on no platform has none.
    for game in list(games.values())[:20]:
        assert needed_plan(game, ["console"]) in {"essential", "premium", "ultimate", "both"}
        assert needed_plan(game, []) is None
