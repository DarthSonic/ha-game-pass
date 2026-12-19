"""Reminders for single games: set in the dashboard, sent once per game and platform."""

from __future__ import annotations

from typing import Any

from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from .conftest import FakeCatalog, sigl
from .test_init import entity_id, refresh, setup, state

# Announced for console and PC, same product id, on 2027-01-07.
ARMATUS = "9NQPJ4M6SMDF"
# A game of the "recently added" lists, not announced.
NEW_GAME = "9NJL0P4CT2NZ"
EA_CATALOG = sigl("ea_play", "catalog")


class Client:
    """The websocket commands the dashboard sends."""

    def __init__(self, client: Any) -> None:
        """Wrap a test client."""
        self._client = client

    async def send(self, **message: Any) -> dict[str, Any]:
        """Send a command and return the whole answer."""
        await self._client.send_json_auto_id(message)
        return await self._client.receive_json()

    async def remind(self, game_id: str, platform: str, enabled: bool = True) -> dict[str, Any]:
        """Add or remove a reminder."""
        return await self.send(
            type="xbox_game_pass/set_reminder",
            game_id=game_id,
            platform=platform,
            enabled=enabled,
        )

    async def watch(self, game_id: str, enabled: bool = True) -> dict[str, Any]:
        """Put a game on the watchlist or take it off."""
        return await self.send(type="xbox_game_pass/set_watch", game_id=game_id, enabled=enabled)

    async def status(self) -> dict[str, Any]:
        """Who sends reminders."""
        answer = await self.send(type="xbox_game_pass/reminder_status")
        assert answer["success"], answer
        return answer["result"]


async def client_for(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> Client:
    """A websocket client of the dashboard."""
    return Client(await hass_ws_client(hass))


def arrive(catalog: FakeCatalog, platform: str, game_id: str) -> None:
    """The game moves from the announced to the recently added games of a platform."""
    coming = sigl(platform, "coming")
    new = sigl(platform, "new")
    catalog.set_ids(coming, [gid for gid in catalog.ids(coming) if gid != game_id])
    catalog.set_ids(new, [game_id, *catalog.ids(new)])


async def reload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Restart the entry, as after a restart of Home Assistant."""
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def test_reminder_fires_once_on_its_platform(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A PC reminder ignores the console, fires once on PC and is then gone."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)

    answer = await client.remind(ARMATUS, "pc")
    assert answer["success"], answer
    assert answer["result"] == {"game_id": ARMATUS, "reminders": ["pc"], "watched": True}
    reminders = state(hass, entry, "sensor", "all", "reminders")
    assert reminders.state == "1"
    game = reminders.attributes["games"][0]
    assert game["title"] == "Armatus"
    assert game["reminders"] == ["pc"]
    assert game["game_pass"] == ["console", "pc"]
    assert game["date"] == "2027-01-07T17:00:00+00:00"

    # On console first: the PC reminder stays quiet.
    arrive(catalog, "console", ARMATUS)
    await refresh(hass, entry)
    for platform in ("console", "pc", "all"):
        assert state(hass, entry, "event", platform, "game_news").state == STATE_UNKNOWN
    assert state(hass, entry, "sensor", "all", "reminders").state == "1"

    # The reminder is kept over a restart.
    await reload(hass, entry)
    assert state(hass, entry, "sensor", "all", "reminders").state == "1"

    arrive(catalog, "pc", ARMATUS)
    await refresh(hass, entry)
    pc_event = state(hass, entry, "event", "pc", "game_news")
    assert pc_event.attributes["event_type"] == "reminder"
    assert pc_event.attributes["reminder_platform"] == "pc"
    assert pc_event.attributes["titles"] == ["Armatus"]
    assert pc_event.attributes["games"][0]["game_pass"] == ["pc"]
    all_event = state(hass, entry, "event", "all", "game_news")
    assert all_event.attributes["event_type"] == "reminder"
    assert all_event.attributes["platform"] == "all"
    assert all_event.attributes["reminder_platform"] == "pc"
    assert all_event.attributes["platform_entity_id"] == entity_id(
        hass, entry, "event", "pc", "game_news"
    )
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN
    # The game stays on the watchlist, without the reminder.
    watched = state(hass, entry, "sensor", "all", "reminders")
    assert watched.state == "1"
    assert watched.attributes["games"][0]["reminders"] == []
    assert watched.attributes["games"][0]["watch"] == "available"

    # Fired once: neither the next check nor a restart sends it again.
    fired = pc_event.state
    await refresh(hass, entry)
    await reload(hass, entry)
    assert state(hass, entry, "event", "pc", "game_news").state == fired
    assert (
        state(hass, entry, "sensor", "all", "reminders").attributes["games"][0]["reminders"] == []
    )


async def test_reminder_of_a_game_that_arrived_while_offline(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A game that arrived during a restart is reminded of at the first check."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert (await client.remind(ARMATUS, "console"))["success"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    arrive(catalog, "console", ARMATUS)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["event_type"] == "reminder"
    assert event.attributes["titles"] == ["Armatus"]


async def test_game_listed_before_its_date_waits(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    freezer,
) -> None:
    """In the catalog ahead of its date, the reminder waits for the date."""
    console_catalog = sigl("console", "catalog")
    assert ARMATUS in catalog.ids(console_catalog)  # as in the captured lists
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert (await client.remind(ARMATUS, "console"))["success"]
    await refresh(hass, entry)
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN

    freezer.move_to("2027-01-07T17:10:00+00:00")
    await refresh(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["event_type"] == "reminder"
    assert event.attributes["titles"] == ["Armatus"]


async def test_ea_play_reminder_waits_for_the_date(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    freezer,
) -> None:
    """EA Play lists announced games in its catalog; the date decides there."""
    catalog.add_product(
        "9TESTEAPLAY1",
        like="9N74KFV7253H",
        ProductTitle="EA Future",
        remote={
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K5DH": {"EntryDateUTC": "2026-12-20T17:00:00Z"}
            }
        },
    )
    catalog.set_ids(EA_CATALOG, [*catalog.ids(EA_CATALOG), "9TESTEAPLAY1"])
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert (await client.remind("9TESTEAPLAY1", "ea_play"))["success"]

    await refresh(hass, entry)
    assert state(hass, entry, "event", "ea_play", "game_news").state == STATE_UNKNOWN
    assert state(hass, entry, "sensor", "all", "reminders").state == "1"

    freezer.move_to("2026-12-20T17:30:00+00:00")
    await refresh(hass, entry)
    event = state(hass, entry, "event", "ea_play", "game_news")
    assert event.attributes["event_type"] == "reminder"
    assert event.attributes["titles"] == ["EA Future"]
    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert [(g["title"], g["reminders"], g["watch"]) for g in games] == [
        ("EA Future", [], "available")
    ]


async def test_set_reminder_checks_the_request(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Only announced games on a real platform; removing is always fine."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)

    unknown = await client.remind("9UNKNOWN0000", "console")
    assert unknown["error"]["code"] == "not_found"
    not_coming = await client.remind(NEW_GAME, "console")
    assert not_coming["error"]["code"] == "not_coming"
    other_platform = await client.remind(ARMATUS, "ea_play")
    assert other_platform["error"]["code"] == "not_coming"
    all_platforms = await client.remind(ARMATUS, "all")
    assert all_platforms["error"]["code"] == "invalid_format"

    assert (await client.remind(ARMATUS, "console"))["result"]["reminders"] == ["console"]
    assert (await client.remind(ARMATUS, "pc"))["result"]["reminders"] == ["console", "pc"]
    # Twice is the same as once.
    assert (await client.remind(ARMATUS, "pc"))["result"]["reminders"] == ["console", "pc"]
    # One game on the watchlist, with two reminders.
    assert state(hass, entry, "sensor", "all", "reminders").state == "1"
    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert [g["reminders"] for g in games] == [["console", "pc"]]

    assert (await client.remind(ARMATUS, "console", False))["result"]["reminders"] == ["pc"]
    assert (await client.remind(NEW_GAME, "console", False))["result"]["reminders"] == []
    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert [g["reminders"] for g in games] == [["pc"]]


async def test_reminder_of_a_game_that_is_no_longer_announced(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A game taken off the announcements stays in the list, marked, until removed."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert (await client.remind(ARMATUS, "console"))["success"]
    for platform in ("console", "pc"):
        coming = sigl(platform, "coming")
        catalog.set_ids(coming, [gid for gid in catalog.ids(coming) if gid != ARMATUS])
    await refresh(hass, entry)
    await reload(hass, entry)

    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert games[0]["title"] == "Armatus"
    assert games[0]["not_coming"] is True
    assert games[0]["watch"] == "gone"
    assert games[0]["reminders"] == ["console"]
    assert (await client.remind(ARMATUS, "console", False))["result"]["reminders"] == []
    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert [(g["title"], g["reminders"]) for g in games] == [("Armatus", [])]
    assert (await client.watch(ARMATUS, False))["result"]["watched"] is False
    assert state(hass, entry, "sensor", "all", "reminders").attributes["games"] == []


async def test_reminder_of_an_unknown_game_can_be_removed(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A reminder can be removed also when the entry no longer knows its game."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert (await client.remind(ARMATUS, "console"))["success"]
    entry.runtime_data._games.pop(ARMATUS)  # as if the details were lost
    entry.runtime_data.async_update_listeners()
    await hass.async_block_till_done()

    assert not entry.runtime_data.has_game(ARMATUS)
    assert (await client.remind(ARMATUS, "console", False))["result"]["reminders"] == []
    games = state(hass, entry, "sensor", "all", "reminders").attributes["games"]
    assert [(g["title"], g["reminders"]) for g in games] == [("Armatus", [])]
    assert (await client.watch(ARMATUS, False))["result"]["watched"] is False
    assert state(hass, entry, "sensor", "all", "reminders").state == "0"
    # Setting one needs the game.
    assert (await client.remind(ARMATUS, "console"))["error"]["code"] == "not_found"
    assert (await client.watch(ARMATUS))["error"]["code"] == "not_found"


async def test_reminder_status_without_automation(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Without an automation nobody sends reminders; the dashboard says so."""
    await setup(hass, entry)
    client = await client_for(hass, hass_ws_client)
    assert await client.status() == {
        "listening": {"console": False, "pc": False, "ea_play": False},
        "watchlist": {"console": False, "pc": False, "ea_play": False},
        "watch_days": 3,
        "outdated": False,
    }
