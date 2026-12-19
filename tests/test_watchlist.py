"""The watchlist: kept from 0.3's reminders, a to-do list, departures, installed games."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.components.media_player import BrowseMedia, MediaClass
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import Event, HomeAssistant, ServiceCall, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.xbox_game_pass.const import DOMAIN

from .conftest import FakeCatalog, make_entry, sigl
from .test_blueprint import automation, install_blueprint
from .test_init import entity_id, refresh, setup, state
from .test_reminders import ARMATUS, client_for, reload

# Leaves console and PC on 2027-01-01 10:00 UTC (13 days after the test's now).
HOUSE_FLIPPER = "9NBFGKQLMV33"
ARKHERON = "9NFZHXPSB473"  # the same, as "Arkheron (Game Preview)"
LEAVING = (sigl("console", "leaving"), sigl("pc", "leaving"))
CONSOLE_PLAYER = "media_player.xbox"


@pytest.fixture
def entry() -> MockConfigEntry:
    """An entry that reads the details of the whole catalog, as by default.

    House Flipper is then known also while it is in no list of leaving games.
    """
    return make_entry(catalog_details=True)


def news(hass: HomeAssistant, entry: MockConfigEntry, platform: str) -> list[dict[str, Any]]:
    """Collect the watchlist events of a news entity, as they fire.

    The state is the time of the last event; one restored after a reload is no new one.
    """
    fired: list[dict[str, Any]] = []
    seen: set[str] = set()
    watched = entity_id(hass, entry, "event", platform, "game_news")

    @callback
    def listen(event: Event) -> None:
        new = event.data.get("new_state")
        if (
            event.data["entity_id"] == watched
            and new is not None
            and new.attributes.get("event_type") == "watchlist"
            and new.state not in seen
        ):
            seen.add(new.state)
            fired.append(dict(new.attributes))

    hass.bus.async_listen("state_changed", listen)
    return fired


def leave_later(catalog: FakeCatalog) -> None:
    """House Flipper is not in the lists of leaving games (yet)."""
    for leaving in LEAVING:
        catalog.set_ids(leaving, [gid for gid in catalog.ids(leaving) if gid != HOUSE_FLIPPER])


def leave_now(catalog: FakeCatalog) -> None:
    """Microsoft puts House Flipper on the lists of leaving games."""
    for leaving in LEAVING:
        catalog.set_ids(leaving, [*catalog.ids(leaving), HOUSE_FLIPPER])


async def todo_items(hass: HomeAssistant, entry: MockConfigEntry) -> list[dict[str, Any]]:
    """The items of the watchlist's to-do list."""
    todo = entity_id(hass, entry, "todo", "all", "watchlist")
    answer = await hass.services.async_call(
        "todo", "get_items", {"entity_id": todo}, blocking=True, return_response=True
    )
    return answer[todo]["items"]


async def test_reminders_of_0_3_become_the_watchlist(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    """Each reminded game becomes one entry that keeps its reminders."""
    hass_storage[f"{DOMAIN}.{entry.entry_id}"] = {
        "version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": {
            "reminders": [
                {"game_id": ARMATUS, "platform": "console", "title": "Armatus", "url": "u"},
                {"game_id": ARMATUS, "platform": "pc", "title": "Armatus", "url": "u"},
            ]
        },
    }
    await setup(hass, entry)

    watched = state(hass, entry, "sensor", "all", "reminders")
    assert watched.state == "1"
    game = watched.attributes["games"][0]
    assert (game["title"], game["reminders"], game["watch"]) == (
        "Armatus",
        ["console", "pc"],
        "coming",
    )
    assert state(hass, entry, "todo", "all", "watchlist").state == "1"
    assert await todo_items(hass, entry) == [
        {
            "uid": ARMATUS,
            "summary": "Armatus",
            "status": "needs_action",
            "due": "2027-01-07",
            "description": "Coming to Game Pass on Jan 07, 2027 · Console, PC",
        }
    ]

    await entry.runtime_data.async_save()
    saved = hass_storage[f"{DOMAIN}.{entry.entry_id}"]["data"]
    assert [item["game_id"] for item in saved["watchlist"]] == [ARMATUS]
    # 0.3 still finds its reminders after a downgrade.
    assert [(r["game_id"], r["platform"]) for r in saved["reminders"]] == [
        (ARMATUS, "console"),
        (ARMATUS, "pc"),
    ]


async def test_watch_from_the_dashboard(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Any known game can be watched; it stays over a restart until taken off."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)

    answer = await client.watch(HOUSE_FLIPPER)
    assert answer["result"] == {"game_id": HOUSE_FLIPPER, "watched": True, "reminders": []}
    await reload(hass, entry)
    game = state(hass, entry, "sensor", "all", "reminders").attributes["games"][0]
    assert (game["title"], game["watch"], game["exit"]) == (
        "House Flipper",
        "leaving",
        "2027-01-01T10:00:00+00:00",
    )
    assert game["game_pass"] == ["console", "pc"]
    item = (await todo_items(hass, entry))[0]
    assert item["due"] == "2027-01-01"
    assert item["description"] == "Leaving Game Pass on Jan 01, 2027 · Console, PC"

    assert (await client.watch(HOUSE_FLIPPER, False))["result"]["watched"] is False
    assert state(hass, entry, "sensor", "all", "reminders").attributes["games"] == []
    assert (await client.watch("9UNKNOWN0000"))["error"]["code"] == "not_found"


async def test_departure_announced_then_last_call(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """When Microsoft announces it, and three days before; once each, also on 'all'."""
    leave_later(catalog)
    await setup(hass, entry)
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)
    console, everything = news(hass, entry, "console"), news(hass, entry, "all")

    leave_now(catalog)
    await refresh(hass, entry)
    assert [(e["stage"], e["titles"]) for e in console] == [("announced", ["House Flipper"])]
    assert len(everything) == 1
    merged = everything[0]
    assert merged["stage"] == "announced"
    assert merged["reminder_platforms"] == ["console", "pc"]
    assert "reminder_platform" not in merged
    assert merged["games"][0]["game_pass"] == ["console", "pc"]
    assert merged["platform_entities"] == {
        "console": entity_id(hass, entry, "event", "console", "game_news"),
        "pc": entity_id(hass, entry, "event", "pc", "game_news"),
    }

    await refresh(hass, entry)
    await reload(hass, entry)
    assert len(console) == 1  # not again

    freezer.move_to("2026-12-29T10:30:00+00:00")
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["announced", "final"]
    assert [e["stage"] for e in everything] == ["announced", "final"]
    await refresh(hass, entry)
    assert len(console) == 2


async def test_departure_announced_late_sends_one_message(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """Announced within the last days, a departure gets only the last call."""
    leave_later(catalog)
    await setup(hass, entry)
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)
    console = news(hass, entry, "console")

    freezer.move_to("2026-12-30T12:00:00+00:00")
    leave_now(catalog)
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["final"]


async def test_already_leaving_when_watched(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """The dashboard showed the departure: only the last call comes, and a new date."""
    await setup(hass, entry)
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)
    console = news(hass, entry, "console")
    await refresh(hass, entry)
    assert console == []

    freezer.move_to("2026-12-29T10:30:00+00:00")
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["final"]

    # Microsoft moves the departure: reported again.
    later = {"ExitDateUTC": "2027-01-31T10:00:00Z"}
    product = catalog.remote[HOUSE_FLIPPER]["PassMetadataByPassProductId"]
    for pass_id in product:
        product[pass_id] = {**product[pass_id], **later}
    entry.runtime_data._fetched.clear()
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["final", "announced"]
    assert console[-1]["games"][0]["exit"] == "2027-01-31T10:00:00+00:00"


async def test_no_last_call_with_zero_days_or_ticked_off(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """0 days sends no last call; a ticked-off game gets no messages at all."""
    leave_later(catalog)
    await setup(hass, entry)
    coordinator = entry.runtime_data
    await coordinator.async_set_watch(HOUSE_FLIPPER, True)
    await coordinator.async_set_watch(ARMATUS, True)
    days = entity_id(hass, entry, "number", "all", "watch_days")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": days, "value": 0}, blocking=True
    )
    assert hass.states.get(days).state == "0"
    await reload(hass, entry)
    assert coordinator is not entry.runtime_data
    assert entry.runtime_data.watch_days == 0

    console = news(hass, entry, "console")
    leave_now(catalog)
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["announced"]
    freezer.move_to("2026-12-31T12:00:00+00:00")
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["announced"]

    # Ticked off in the to-do list: nothing more.
    todo = entity_id(hass, entry, "todo", "all", "watchlist")
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": todo, "item": HOUSE_FLIPPER, "status": "completed"},
        blocking=True,
    )
    items = await todo_items(hass, entry)
    assert [(i["summary"], i["status"]) for i in items] == [
        ("Armatus", "needs_action"),
        ("House Flipper", "completed"),
    ]
    assert state(hass, entry, "sensor", "all", "reminders").state == "1"
    await hass.services.async_call(
        "number", "set_value", {"entity_id": days, "value": 3}, blocking=True
    )
    await refresh(hass, entry)
    assert [e["stage"] for e in console] == ["announced"]


async def test_todo_list_adds_by_title_and_removes(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A typed title is looked up in the catalogs; titles cannot be changed."""
    await setup(hass, entry)
    todo = entity_id(hass, entry, "todo", "all", "watchlist")

    await hass.services.async_call(
        "todo", "add_item", {"entity_id": todo, "item": "house flipper"}, blocking=True
    )
    assert [i["summary"] for i in await todo_items(hass, entry)] == ["House Flipper"]
    with pytest.raises(ServiceValidationError) as raised:
        await hass.services.async_call(
            "todo", "add_item", {"entity_id": todo, "item": "No Such Game"}, blocking=True
        )
    assert raised.value.translation_key == "watch_no_match"
    with pytest.raises(ServiceValidationError) as raised:
        await hass.services.async_call(
            "todo",
            "update_item",
            {"entity_id": todo, "item": HOUSE_FLIPPER, "rename": "Flipper"},
            blocking=True,
        )
    assert raised.value.translation_key == "watch_rename"

    await hass.services.async_call(
        "todo", "remove_item", {"entity_id": todo, "item": "House Flipper"}, blocking=True
    )
    assert await todo_items(hass, entry) == []


class Consoles:
    """The Xbox integration's console and what it says is installed."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Add the console and answer browse_media for it."""
        self.installed: list[str] = []
        self.failing = False
        er.async_get(hass).async_get_or_create(
            "media_player", "xbox", "console-1", suggested_object_id="xbox"
        )
        hass.states.async_set(CONSOLE_PLAYER, STATE_OFF)
        hass.services.async_register(
            "media_player", "browse_media", self._browse, supports_response=SupportsResponse.ONLY
        )

    async def _browse(self, call: ServiceCall) -> dict[str, Any]:
        """Answer like the media player service does: with a BrowseMedia, not a dict.

        Only the way out to the frontend or the REST API turns the answer into a dict.
        """
        if self.failing:
            raise HomeAssistantError("console not reachable")
        assert call.data["media_content_type"] == "game"
        assert call.data["media_content_id"] == "Game"
        children = [
            BrowseMedia(
                media_class=MediaClass.GAME,
                media_content_id=gid,
                media_content_type="game",
                title=gid,
                can_play=True,
                can_expand=False,
            )
            for gid in self.installed
        ]
        games = BrowseMedia(
            media_class=MediaClass.DIRECTORY,
            media_content_id="Game",
            media_content_type="game",
            title="Games",
            can_play=False,
            can_expand=True,
            children=children,
        )
        return {CONSOLE_PLAYER: games}


async def test_installed_games_fill_the_watchlist(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Game Pass games on the console come and go with the installation."""
    consoles = Consoles(hass)
    # House Flipper leaves, Armatus is pre-installed, the last one is a bought game.
    consoles.installed = [HOUSE_FLIPPER, ARMATUS, "9BOUGHTGAME1"]
    await setup(hass, entry)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    switch = entity_id(hass, entry, "switch", "all", "watch_installed")
    # On from the start: the installed games are on the list right after the setup.
    assert hass.states.get(switch).state == STATE_ON
    assert {i.title for i in coordinator.watchlist} == {"House Flipper", "Armatus"}
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert coordinator.watchlist == []
    console = news(hass, entry, "console")

    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    await hass.async_block_till_done()
    games = {
        g["title"]: g for g in state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    }
    assert set(games) == {"House Flipper", "Armatus"}
    assert games["House Flipper"]["source"] == "installed"
    assert games["House Flipper"]["game_pass"] == ["console"]  # followed on the console only
    assert games["Armatus"]["reminders"] == ["console"]  # tell when it can be played
    # Put there without anyone seeing the dashboard: the departure is reported.
    assert [(e["stage"], e["titles"]) for e in console] == [("announced", ["House Flipper"])]
    assert hass.states.get(switch).attributes["installed_games"] == 3
    assert hass.states.get(switch).attributes["watched_games"] == 2

    # A console that does not answer takes nothing off the list.
    consoles.failing = True
    consoles.installed = []
    await coordinator.async_sync_installed()
    assert len(coordinator.watchlist) == 2

    # Uninstalled: off the list; taken off by hand: not put back while installed.
    consoles.failing = False
    consoles.installed = [ARMATUS]
    await coordinator.async_sync_installed()
    assert [i.title for i in coordinator.watchlist] == ["Armatus"]
    await coordinator.async_remove_watch([ARMATUS])
    await coordinator.async_sync_installed()
    assert coordinator.watchlist == []

    # Watched by hand, a game stays when it is uninstalled.
    consoles.installed = [HOUSE_FLIPPER]
    await coordinator.async_sync_installed()
    await coordinator.async_set_watch(HOUSE_FLIPPER, True)
    consoles.installed = []
    await coordinator.async_sync_installed()
    assert [(i.title, i.source) for i in coordinator.watchlist] == [("House Flipper", "manual")]

    # Kept over a restart; switched off, the games it added leave.
    consoles.installed = [ARMATUS]
    await reload(hass, entry)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert coordinator.watch_installed
    assert {i.title for i in coordinator.watchlist} == {"House Flipper", "Armatus"}
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert [i.title for i in coordinator.watchlist] == ["House Flipper"]
    # Switched off, it stays off over a restart: the default is only for the first start.
    await reload(hass, entry)
    await hass.async_block_till_done()
    assert hass.states.get(switch).state == STATE_OFF
    assert [i.title for i in entry.runtime_data.watchlist] == ["House Flipper"]


async def test_no_installed_games_without_the_console_catalog(
    hass: HomeAssistant, catalog: FakeCatalog
) -> None:
    """PC Game Pass reads no console; the switch is not there."""
    entry = make_entry(tier="pc_game_pass", platforms=["pc", "ea_play"])
    await setup(hass, entry)
    unique_id = f"{entry.entry_id}_all_watch_installed"
    assert er.async_get(hass).async_get_entity_id("switch", DOMAIN, unique_id) is None


async def test_blueprint_sends_departures(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, freezer
) -> None:
    """Announced and last call, once on 'all', with the days left."""
    leave_later(catalog)
    await setup(hass, entry)
    path = install_blueprint(hass)
    calls = async_mock_service(hass, "notify", "tv")
    off_calls = async_mock_service(hass, "notify", "tv_off")
    everything = entity_id(hass, entry, "event", "all", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                automation(
                    path, event_entities=[everything], language="de", notify_services=["tv"]
                ),
                automation(
                    path, event_entities=[everything], watchlist=False, notify_services=["tv_off"]
                ),
            ]
        },
    )
    await hass.async_block_till_done()
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)

    leave_now(catalog)
    await refresh(hass, entry)
    freezer.move_to("2026-12-29T10:30:00+00:00")
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert [call.data for call in calls] == [
        {"title": "Merkliste: verlässt den Game Pass", "message": "House Flipper (bis 01.01.)"},
        {
            "title": "Merkliste: letzte Tage im Game Pass",
            "message": "House Flipper (bis 01.01., noch 3 Tage)",
        },
    ]
    assert off_calls == []


async def _departure_messages(
    hass: HomeAssistant, entry: MockConfigEntry, listened: list[str]
) -> list[ServiceCall]:
    """An automation on these news entities; the notify calls it will make."""
    path = install_blueprint(hass)
    calls = async_mock_service(hass, "notify", "tv")
    entities = [entity_id(hass, entry, "event", p, "game_news") for p in listened]
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                automation(path, event_entities=entities, language="de", notify_services=["tv"])
            ]
        },
    )
    await hass.async_block_till_done()
    return calls


@pytest.mark.parametrize("other", ["console", "ea_play"])
async def test_blueprint_on_all_and_one_platform(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, other: str
) -> None:
    """Listening to all platforms and one more, a departure on console and PC comes once."""
    leave_later(catalog)
    await setup(hass, entry)
    calls = await _departure_messages(hass, entry, ["all", other])
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)

    leave_now(catalog)
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert [call.data["message"] for call in calls] == ["House Flipper (bis 01.01.)"]


async def test_blueprint_keeps_games_of_unheard_platforms(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """One game leaves the console, one PC: the console one comes there, the PC one on 'all'."""
    for leaving in LEAVING:
        catalog.set_ids(
            leaving, [g for g in catalog.ids(leaving) if g not in (HOUSE_FLIPPER, ARKHERON)]
        )
    await setup(hass, entry)
    calls = await _departure_messages(hass, entry, ["all", "console"])
    coordinator = entry.runtime_data
    await coordinator.async_set_watch(HOUSE_FLIPPER, True)
    await coordinator.async_set_watch(ARKHERON, True)

    console, pc = LEAVING
    catalog.set_ids(console, [*catalog.ids(console), HOUSE_FLIPPER])
    catalog.set_ids(pc, [*catalog.ids(pc), ARKHERON])
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert sorted(call.data["message"] for call in calls) == [
        "Arkheron (Game Preview) (bis 01.01.)",
        "House Flipper (bis 01.01.)",
    ]
