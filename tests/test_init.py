"""Setup, entities and change events, against the captured catalog."""

from __future__ import annotations

import json
from datetime import timedelta
from unittest.mock import patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.xbox_game_pass.const import DOMAIN, FILTER_ALL, LIST_CATALOG
from custom_components.xbox_game_pass.diagnostics import async_get_config_entry_diagnostics

from .common import FakeCatalog, make_entry, sigl

CONSOLE_NEW = sigl("console", "new")
CONSOLE_COMING = sigl("console", "coming")
CONSOLE_LEAVING = sigl("console", "leaving")
PC_NEW = sigl("pc", "new")


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add and set up the entry."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def refresh(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Run one check now."""
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


def entity_id(
    hass: HomeAssistant, entry: MockConfigEntry, domain: str, platform: str, key: str
) -> str:
    """Entity id from the unique id, independent of the language."""
    found = er.async_get(hass).async_get_entity_id(
        domain, DOMAIN, f"{entry.entry_id}_{platform}_{key}"
    )
    assert found, f"{domain} {platform} {key} missing"
    return found


def state(hass: HomeAssistant, entry: MockConfigEntry, domain: str, platform: str, key: str):
    """Current state of an entity of the entry."""
    current = hass.states.get(entity_id(hass, entry, domain, platform, key))
    assert current is not None
    return current


def titles(item) -> list[str]:
    """Titles in the games attribute."""
    return [game["title"] for game in item.attributes["games"]]


async def test_sensors(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """New, coming and leaving games per platform, add-ons left out."""
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED

    new_console = state(hass, entry, "sensor", "console", "new_games")
    assert titles(new_console) == [
        "DOOM Eternal: The Ancient Gods, Part Two",
        "DOOM Eternal: The Ancient Gods - Part One",
    ]
    assert new_console.state == "2"
    assert new_console.attributes["window_weeks"] == 4
    first = new_console.attributes["games"][0]
    assert first["url"].startswith("https://www.xbox.com/de-de/games/store/")
    assert first["game_pass"] == ["console"]

    new_pc = state(hass, entry, "sensor", "pc", "new_games")
    assert all(not game["dlc"] for game in new_pc.attributes["games"])
    assert "BioShock: Legacy Edition" in titles(new_pc)

    new_all = state(hass, entry, "sensor", "all", "new_games")
    ids = [game["id"] for game in new_all.attributes["games"]]
    assert len(ids) == len(set(ids))
    assert int(new_all.state) == len(ids)
    bioshock = next(
        g for g in new_all.attributes["games"] if g["title"] == "BioShock: Legacy Edition"
    )
    assert bioshock["game_pass"] == ["pc"]

    coming = state(hass, entry, "sensor", "console", "coming_soon")
    assert titles(coming)[0] == "Armatus"
    assert coming.state == "6"

    leaving = state(hass, entry, "sensor", "console", "leaving_soon")
    assert set(titles(leaving)) == {"House Flipper", "Arkheron (Game Preview)", "TRIALS of MANA"}
    assert all(game["days_left"] == 14 for game in leaving.attributes["games"])

    departure = state(hass, entry, "sensor", "console", "next_departure")
    assert departure.state == "2027-01-01T10:00:00+00:00"
    arrival = state(hass, entry, "sensor", "console", "next_arrival")
    assert arrival.attributes["title"] == "Armatus"

    assert state(hass, entry, "sensor", "console", "catalog_size").state == "34"
    assert state(hass, entry, "sensor", "console", "popular").state == "Fortnite"
    value = state(hass, entry, "sensor", "pc", "new_games_value")
    assert float(value.state) > 0
    assert value.attributes["unit_of_measurement"] == "EUR"


async def test_add_ons_when_wanted(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """With the option, add-ons count as new games."""
    entry = make_entry(include_dlc=True)
    await setup(hass, entry)
    new_console = state(hass, entry, "sensor", "console", "new_games")
    assert "Starfield: Shattered Space" in titles(new_console)


async def test_calendar(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """Arrivals and departures as all-day events."""
    await setup(hass, entry)
    calendar = entity_id(hass, entry, "calendar", "console", "calendar")
    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": calendar, "start_date_time": "2026-12-01 00:00:00", "duration": {"days": 60}},
        blocking=True,
        return_response=True,
    )
    events = result[calendar]["events"]
    summaries = [event["summary"] for event in events]
    assert any("House Flipper" in s for s in summaries)
    assert any("Armatus" in s for s in summaries)
    armatus = next(e for e in events if "Armatus" in e["summary"])
    assert armatus["start"] == "2027-01-07"
    assert "xbox.com" in armatus["description"]


async def test_first_check_is_silent_then_new_game_is_announced(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The first check only learns the lists; a later new game fires 'added'."""
    await setup(hass, entry)
    console_event = state(hass, entry, "event", "console", "game_news")
    assert console_event.state == STATE_UNKNOWN

    catalog.add_product(
        "9TESTGAME001",
        like="9NJL0P4CT2NZ",
        ProductTitle="Test Adventure",
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    catalog.set_ids(CONSOLE_NEW, ["9TESTGAME001", *catalog.ids(CONSOLE_NEW)])
    await refresh(hass, entry)

    console_event = state(hass, entry, "event", "console", "game_news")
    assert console_event.attributes["event_type"] == "added"
    assert console_event.attributes["titles"] == ["Test Adventure"]
    assert console_event.attributes["count"] == 1
    assert console_event.attributes["games"][0]["image"]
    all_event = state(hass, entry, "event", "all", "game_news")
    assert all_event.attributes["event_type"] == "added"
    assert state(hass, entry, "event", "pc", "game_news").state == STATE_UNKNOWN

    # The same lists again: nothing new.
    before = state(hass, entry, "event", "console", "game_news").state
    await refresh(hass, entry)
    assert state(hass, entry, "event", "console", "game_news").state == before


async def test_older_game_is_shown_but_not_announced(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A game that joined two weeks ago counts as new, but is no news anymore."""
    await setup(hass, entry)
    catalog.add_product(
        "9TESTGAME002",
        like="9NJL0P4CT2NZ",
        ProductTitle="Late Listing",
        mobile={"ConsoleComingSoonDate": "2026-12-04T08:00:00Z"},
    )
    catalog.set_ids(CONSOLE_NEW, [*catalog.ids(CONSOLE_NEW), "9TESTGAME002"])
    await refresh(hass, entry)
    assert "Late Listing" in titles(state(hass, entry, "sensor", "console", "new_games"))
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN


async def test_announced_and_leaving(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """New entries of the coming and leaving lists fire their own events."""
    await setup(hass, entry)
    catalog.add_product(
        "9TESTGAME003",
        like="9NQPJ4M6SMDF",
        ProductTitle="Future Game",
        mobile={"ConsoleComingSoonDate": "2027-02-01T17:00:00Z"},
    )
    catalog.set_ids(CONSOLE_COMING, [*catalog.ids(CONSOLE_COMING), "9TESTGAME003"])
    await refresh(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["event_type"] == "announced"
    assert event.attributes["titles"] == ["Future Game"]

    catalog.set_ids(CONSOLE_LEAVING, [*catalog.ids(CONSOLE_LEAVING), "9N42SSSX2MTG"])
    catalog.remote["9N42SSSX2MTG"]["PassMetadataByPassProductId"]["CFQ7TTC0K6L8"]["ExitDateUTC"] = (
        "2027-01-15T10:00:00Z"
    )
    # Details are cached for a day; let the cache expire.
    entry.runtime_data._fetched.clear()
    await refresh(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["event_type"] == "leaving"
    assert event.attributes["games"][0]["exit"] == "2027-01-15T10:00:00+00:00"


async def test_failing_list_keeps_last_data(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A list that fails keeps its last content and announces nothing."""
    await setup(hass, entry)
    catalog.failing_lists.add(CONSOLE_NEW)
    await refresh(hass, entry)
    assert state(hass, entry, "sensor", "console", "new_games").state == "2"
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN

    catalog.failing_lists.clear()
    catalog.add_product(
        "9TESTGAME004",
        like="9NJL0P4CT2NZ",
        ProductTitle="Back Online",
        mobile={"ConsoleComingSoonDate": "2026-12-18T09:00:00Z"},
    )
    catalog.set_ids(CONSOLE_NEW, [*catalog.ids(CONSOLE_NEW), "9TESTGAME004"])
    await refresh(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["titles"] == ["Back Online"]


async def test_everything_failing_makes_entities_unavailable(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """When no list can be read, the entities are unavailable until the next check."""
    await setup(hass, entry)
    catalog.failing_lists.update(
        s for kinds in entry.runtime_data.lists.values() for s in kinds.values()
    )
    await refresh(hass, entry)
    assert state(hass, entry, "sensor", "console", "new_games").state == STATE_UNAVAILABLE


async def test_missing_details_do_not_flood(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Lists without details on the first check: no burst of news when details come."""
    catalog.fail_products = True
    await setup(hass, entry)
    assert state(hass, entry, "sensor", "console", "new_games").state == "0"
    catalog.fail_products = False
    await refresh(hass, entry)
    assert state(hass, entry, "sensor", "console", "new_games").state == "2"
    for platform in ("console", "pc", "ea_play", "all"):
        assert state(hass, entry, "event", platform, "game_news").state == STATE_UNKNOWN


async def test_news_found_at_startup_reach_the_event_entity(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The lists are remembered over a restart; news of the first check is not lost."""
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    catalog.add_product(
        "9TESTGAME005",
        like="9NJL0P4CT2NZ",
        ProductTitle="Arrived Overnight",
        mobile={"ConsoleComingSoonDate": "2026-12-18T06:00:00Z"},
    )
    catalog.set_ids(CONSOLE_NEW, [*catalog.ids(CONSOLE_NEW), "9TESTGAME005"])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["titles"] == ["Arrived Overnight"]


async def test_changed_options_do_not_announce_old_games(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A wider window or add-ons show more games, without news about them."""
    await setup(hass, entry)
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "include_dlc": True, "window_weeks": 8}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert "Starfield: Shattered Space" in titles(
        state(hass, entry, "sensor", "console", "new_games")
    )
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN


async def test_check_soon_after_an_arrival(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """A game coming in two hours gets a check shortly after its time."""
    catalog.add_product(
        "9TESTGAME006",
        like="9NQPJ4M6SMDF",
        ProductTitle="Arrives Today",
        mobile={"ConsoleComingSoonDate": "2026-12-18T14:00:00Z"},
    )
    catalog.set_ids(CONSOLE_COMING, ["9TESTGAME006", *catalog.ids(CONSOLE_COMING)])
    await setup(hass, entry)
    calls = catalog.list_calls
    freezer.tick(timedelta(hours=2, minutes=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert catalog.list_calls > calls


async def test_filters_for_recommendations(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Genre and platform narrow the recommendations."""
    await setup(hass, entry)
    recommendations = state(hass, entry, "sensor", "all", "recommendations")
    total = int(recommendations.state)
    assert total > 0

    genre = entity_id(hass, entry, "select", "all", "genre_filter")
    assert "Shooter" in hass.states.get(genre).attributes["options"]
    await hass.services.async_call(
        "select", "select_option", {"entity_id": genre, "option": "Shooter"}, blocking=True
    )
    recommendations = state(hass, entry, "sensor", "all", "recommendations")
    assert 0 < int(recommendations.state) < total
    assert all("Shooter" in g["genres"] for g in recommendations.attributes["games"])

    platform = entity_id(hass, entry, "select", "all", "platform_filter")
    await hass.services.async_call(
        "select", "select_option", {"entity_id": platform, "option": "ea_play"}, blocking=True
    )
    recommendations = state(hass, entry, "sensor", "all", "recommendations")
    assert all(g["game_pass"] == ["ea_play"] for g in recommendations.attributes["games"])


async def test_recommendations_weigh_the_number_of_ratings(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Five stars from one rating no longer lead: 4.95 from ten million does."""
    console = sigl("console", LIST_CATALOG)
    like = catalog.ids(console)[0]
    for product_id, title, score, count in (
        ("9TESTONEVOTE", "One Vote", 5.0, 1),
        ("9TESTCROWD", "Crowd Favourite", 4.95, 10_000_000),
    ):
        catalog.add_product(
            product_id,
            like=like,
            ProductTitle=title,
            mobile={"ReviewScore": score, "ReviewCount": count},
        )
    added = ["9TESTONEVOTE", "9TESTCROWD"]
    catalog.set_ids(console, [*added, *catalog.ids(console)])
    # Without catalog details only the games of the other lists are read in full.
    catalog.set_ids(CONSOLE_NEW, [*added, *catalog.ids(CONSOLE_NEW)])
    await setup(hass, entry)

    games = state(hass, entry, "sensor", "all", "recommendations").attributes["games"]
    titles = [g["title"] for g in games]
    assert titles[0] == "Crowd Favourite"
    assert "One Vote" not in titles[:3]
    # The weighted rating only orders the list: the games keep their own rating.
    assert games[0]["rating"] == 4.95


async def test_recommendations_are_well_rated_and_at_most_100(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Games under a weighted 4.0, and those without a rating, are no recommendations."""
    console = sigl("console", LIST_CATALOG)
    like = catalog.ids(console)[0]
    added = {
        "9TESTPOOR": ("Poorly Rated", {"ReviewScore": 3.1, "ReviewCount": 50_000}),
        "9TESTNONE": ("Never Rated", {"ReviewScore": 0, "ReviewCount": 0}),
        "9TESTGOOD": ("Well Rated", {"ReviewScore": 4.6, "ReviewCount": 50_000}),
    }
    for product_id, (title, mobile) in added.items():
        catalog.add_product(product_id, like=like, ProductTitle=title, mobile=mobile)
    catalog.set_ids(console, [*added, *catalog.ids(console)])
    catalog.set_ids(CONSOLE_NEW, [*added, *catalog.ids(CONSOLE_NEW)])
    with patch("custom_components.xbox_game_pass.coordinator.RECOMMENDATIONS_MAX", 3):
        await setup(hass, entry)
        coordinator = entry.runtime_data
        total, entries = coordinator.recommendations(0, 50)
        assert total == len(entries) == 3
        assert state(hass, entry, "sensor", "all", "recommendations").state == "3"
        coordinator.filters["genre"] = "nothing like it"
        assert coordinator.recommendations() == (0, [])
        coordinator.filters["genre"] = FILTER_ALL

    total, entries = coordinator.recommendations(0, 100)
    titles = {e.game.title for e in entries}
    assert "Well Rated" in titles
    assert not titles & {"Poorly Rated", "Never Rated"}
    assert all(e.game.rating is not None for e in entries)
    assert total == len(entries) <= 100


async def test_pages_of_recommendations(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """The sensor holds the first page; the dashboard asks for the next ones."""
    await setup(hass, entry)
    sensor = state(hass, entry, "sensor", "all", "recommendations")
    total = int(sensor.state)
    first = sensor.attributes["games"]
    assert len(first) == min(total, 20)
    client = await hass_ws_client(hass)

    async def page(offset: int, **extra: int) -> dict:
        await client.send_json_auto_id(
            {"type": "xbox_game_pass/recommendations", "offset": offset, **extra}
        )
        return await client.receive_json()

    answer = (await page(0))["result"]
    assert answer["total"] == total
    assert answer["games"] == first
    _, ordered = entry.runtime_data.recommendations(0, total)
    second = (await page(5, limit=5))["result"]["games"]
    assert [g["id"] for g in second] == [e.game.id for e in ordered[5:10]]
    assert (await page(total))["result"]["games"] == []
    assert not (await page(0, limit=51))["success"]


async def test_minimum_rating_is_gone(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The number of 0.3 leaves the registry when the entry is set up."""
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "number", DOMAIN, f"{entry.entry_id}_all_min_rating", config_entry=entry
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert registry.async_get(old.entity_id) is None


async def test_only_selected_platforms(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Without PC and EA Play only console lists are read and only its entities exist."""
    entry = make_entry(platforms=["console"])
    await setup(hass, entry)
    registry = er.async_get(hass)
    unique_ids = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert f"{entry.entry_id}_console_new_games" in unique_ids
    assert f"{entry.entry_id}_all_new_games" in unique_ids
    assert f"{entry.entry_id}_pc_new_games" not in unique_ids
    assert catalog.list_calls == len(entry.runtime_data.lists["console"]) == 5


async def test_diagnostics(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Diagnostics give counts and titles."""
    await setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["coordinator"]["lists"]["console"]["new"] == 8
    assert "Armatus" in result["views"]["console"]["coming"]
    assert result["setup"] == {"state": "loaded", "reason": None}


async def test_diagnostics_without_setup(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """When the setup failed, the file still comes, with the reason and no counts.

    Home Assistant sets runtime_data only after a successful setup; reading it directly
    made "Download diagnostics" fail with HTTP 500 for exactly the entries it should explain.
    """
    catalog.fail_lists = True
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY

    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["setup"]["state"] == "setup_retry"
    assert "list failed" in result["setup"]["reason"]
    assert result["data"] == dict(entry.data)
    assert "coordinator" not in result
    assert "views" not in result
    json.dumps(result)


async def test_unload(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """The entry unloads cleanly."""
    await setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
