"""The dashboard strategy: generated with Node.js, templates rendered by Home Assistant."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.template import Template
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.xbox_game_pass.search import SEARCH_GROUPS, catalog_search

from .common import FakeCatalog, make_entry, sigl
from .test_init import entity_id as find_entity
from .test_init import setup
from .test_reminders import ARMATUS
from .test_watchlist import HOUSE_FLIPPER

ROOT = Path(__file__).parent.parent
STRATEGY = ROOT / "custom_components" / "xbox_game_pass" / "frontend" / "xbox-game-pass-strategy.js"
RUNNER = Path(__file__).parent / "frontend" / "render_strategy.mjs"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is needed for the strategy")


def _all(registry_items: Any) -> list[Any]:
    """Registry entries; newer Home Assistant versions iterate entries, not keys."""
    items = list(registry_items)
    if items and isinstance(items[0], str):
        return [registry_items.get(key) for key in items]  # older versions
    return items


def hass_snapshot(hass: HomeAssistant, language: str) -> dict[str, Any]:
    """The parts of the frontend's hass object the strategy reads."""
    entities = {
        entry.entity_id: {
            "entity_id": entry.entity_id,
            "platform": entry.platform,
            "device_id": entry.device_id,
            "translation_key": entry.translation_key,
            "hidden": entry.hidden_by is not None,
        }
        for entry in _all(er.async_get(hass).entities)
    }
    devices = {
        device.id: {
            "id": device.id,
            "identifiers": [list(identifier) for identifier in device.identifiers],
            "name": device.name,
            "name_by_user": device.name_by_user,
        }
        for device in _all(dr.async_get(hass).devices)
    }
    states = {
        state.entity_id: {"state": state.state, "attributes": dict(state.attributes)}
        for state in hass.states.async_all()
    }
    return {
        "entities": entities,
        "devices": devices,
        "states": states,
        "language": language,
        # Dates in the time zone of Home Assistant, like the Jinja templates.
        "locale": {"language": language, "time_zone": "server"},
        "config": {"time_zone": hass.config.time_zone},
    }


# What the websocket command answers for a game, with values that must be escaped.
DETAILS = {
    "id": "9TEST",
    "title": "Test",
    "description": "Erste Zeile\n<script>alert(1)</script> & mehr",
    "developer": "id Software",
    "publisher": "Bethesda Softworks",
    "screenshots": ["https://store-images.s-microsoft.com/image/apps.1.shot"],
    "trailers": [
        {
            "title": "Launch Trailer",
            "hls": "https://cdn.trailers.xboxservices.com/a/b-AVS.m3u8?packagedStreaming=true",
            "preview": "https://store-images.s-microsoft.com/image/apps.2.preview",
        },
        {"title": "bad", "hls": "javascript:alert(1)", "preview": None},
    ],
    "hero": "https://store-images.s-microsoft.com/image/apps.3.hero?w=1920",
    "url": "https://www.xbox.com/de-de/games/store/test/9TEST",
    "complete": True,
}


def generate(
    hass: HomeAssistant,
    tmp_path: Path,
    language: str = "de",
    config: dict | None = None,
    search: dict | None = None,
):
    """Run the strategy and the card's HTML builders on the current registries and states.

    With search (an answer of search_catalog and the filters it was asked with) the search
    card's builders run on it, too.
    """
    snapshot = tmp_path / "hass.json"
    snapshot.write_text(json.dumps(hass_snapshot(hass, language), default=str), "utf-8")
    details = tmp_path / "details.json"
    details.write_text(json.dumps(DETAILS), "utf-8")
    extra = []
    if search is not None:
        answer = tmp_path / "search.json"
        answer.write_text(json.dumps(search, default=str), "utf-8")
        extra.append(str(answer))
    result = subprocess.run(
        [
            NODE,
            str(RUNNER),
            str(STRATEGY),
            str(snapshot),
            json.dumps(config or {}),
            str(details),
            *extra,
        ],
        capture_output=True,
        text=True,
        # Node writes UTF-8; without this Windows reads it in its own code page and fails.
        encoding="utf-8",
        check=True,
        timeout=60,
    )
    return json.loads(result.stdout)


def cards(dashboard: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Every card of the dashboard, nested ones too."""

    def walk(card: dict[str, Any]) -> Iterator[dict[str, Any]]:
        yield card
        if "card" in card:
            yield from walk(card["card"])
        for child in card.get("cards", []):
            yield from walk(child)

    for view in dashboard["views"]:
        for section in view.get("sections", []):
            yield from walk(section)


def referenced_entities(card: dict[str, Any]) -> list[str]:
    """Entity ids a card refers to."""
    found = []
    if isinstance(card.get("entity"), str):
        found.append(card["entity"])
    for item in card.get("entities", []):
        found.append(item if isinstance(item, str) else item["entity"])
    for item in card.get("badges", []):
        found.append(item["entity"])
    for condition in card.get("conditions", []):
        found.append(condition["entity"])
    return found


def add_xbox(hass: HomeAssistant) -> None:
    """Entities like the Xbox integration of Home Assistant creates them."""
    xbox = MockConfigEntry(domain="xbox", title="Player One")
    xbox.add_to_hass(hass)
    devices = dr.async_get(hass)
    registry = er.async_get(hass)
    gamer = devices.async_get_or_create(
        config_entry_id=xbox.entry_id, identifiers={("xbox", "2535400000000000")}, name="Player One"
    )
    console = devices.async_get_or_create(
        config_entry_id=xbox.entry_id, identifiers={("xbox", "F000CONSOLE")}, name="Xbox"
    )
    for domain, key, device, state in (
        ("binary_sensor", "online", gamer, "on"),
        ("binary_sensor", "in_game", gamer, "on"),
        ("sensor", "now_playing", gamer, "Some Game"),
        ("sensor", "gamer_score", gamer, "12345"),
        ("sensor", "friends", gamer, "12"),
        ("image", "now_playing", gamer, "2026-12-18T12:00:00+00:00"),
        ("sensor", "free_storage", console, "40.5"),
        ("sensor", "total_storage", console, "802"),
        ("media_player", "xbox", console, "off"),
    ):
        entry = registry.async_get_or_create(
            domain,
            "xbox",
            f"{device.id}_{key}_{domain}",
            config_entry=xbox,
            device_id=device.id,
            translation_key=key,
            suggested_object_id=f"player_one_{key}" if device is gamer else f"xbox_{key}",
        )
        attributes = {"unit_of_measurement": "GiB"} if "storage" in key else {}
        hass.states.async_set(entry.entity_id, state, attributes)


async def test_dashboard_renders(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """All views exist, every entity is real and every template renders."""
    await setup(hass, entry)
    add_xbox(hass)
    result = generate(hass, tmp_path)
    dashboard = result["dashboard"]

    assert result["registered"][0]["type"] == "xbox-game-pass"
    assert result["suggestion"]["title"] == "Xbox Game Pass"
    assert [view["path"] for view in dashboard["views"]] == [
        "new",
        "upcoming",
        "discover",
        "my-xbox",
        "search",
    ]
    assert all(view["type"] == "sections" for view in dashboard["views"])

    rendered: list[str] = []
    game_cards = 0
    for card in cards(dashboard):
        for entity_id in referenced_entities(card):
            assert hass.states.get(entity_id) is not None, f"{card['type']}: {entity_id}"
        if card["type"] == "markdown":
            output = Template(card["content"], hass).async_render(parse_result=False)
            assert "{{" not in output and "{%" not in output
            rendered.append(output)
        if card["type"] == "custom:xbox-game-pass-games":
            game_cards += 1
            assert card["kind"] in {
                "new",
                "coming",
                "leaving",
                "popular",
                "recommendations",
                "reminders",
            }
    assert game_cards == len(result["lists"]) >= 6
    rendered.extend(item["html"] for item in result["lists"])

    text = "\n".join(rendered)
    if dump := os.environ.get("DUMP_DASHBOARD"):
        # For looking at the result: DUMP_DASHBOARD=<folder> pytest tests/test_frontend.py
        Path(dump).mkdir(parents=True, exist_ok=True)
        (Path(dump) / "dashboard.json").write_text(json.dumps(dashboard, indent=2), "utf-8")
        (Path(dump) / "rendered.html").write_text(text, "utf-8")
        shutil.copy(tmp_path / "hass.json", Path(dump) / "hass.json")
        (Path(dump) / "dialog.html").write_text(result["dialog"]["done"], "utf-8")
    assert "DOOM Eternal: The Ancient Gods, Part Two" in text
    assert '<img class="cover" src="https://store-images.s-microsoft.com/' in text
    assert "noch 14 Tage" in text
    assert "Armatus" in text
    assert "07.01.2027" in text
    assert "Termin offen" not in text or "Witchbrook" in text
    assert "✅" in text or "❌" in text  # storage check of the Xbox view
    assert " ·  · " not in text
    assert "1. Fortnite" in text  # the most popular list is numbered

    assert result["cards"][0]["type"] == "xbox-game-pass-games"
    assert result["stub"]["entity"].endswith("new_games")
    assert "overall" in result["stub"]["entity"]  # the combined device is preferred

    # Ultimate has cloud gaming: the filters have the switch, with a toggle.
    switch = find_entity(hass, entry, "switch", "all", "cloud_filter")
    cloud = [c for c in cards(dashboard) if c.get("entity") == switch]
    assert [c["features"] for c in cloud] == [[{"type": "toggle"}]]


async def test_storage_check_keeps_titles_as_text(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """A title with a link or a tag of its own stays text in the Markdown of the check."""
    catalog.add_product(
        "9TESTGAME001",
        like="9NJL0P4CT2NZ",
        ProductTitle="Odd [Win](https://evil.example) <img src=x> & Co",
        mobile={
            "ConsoleComingSoonDate": "2026-12-18T08:00:00Z",
            "ApproximateSizeInBytes": 5 * 1024**3,
        },
    )
    new_list = sigl("console", "new")
    catalog.set_ids(new_list, ["9TESTGAME001", *catalog.ids(new_list)])
    await setup(hass, entry)
    add_xbox(hass)
    dashboard = generate(hass, tmp_path)["dashboard"]

    checks = [
        Template(card["content"], hass).async_render(parse_result=False)
        for card in cards(dashboard)
        if card["type"] == "markdown" and "size_gb" in card["content"]
    ]
    assert len(checks) == 1
    assert (
        "Odd &#91;Win&#93;(https&#58;//evil&#46;example) &lt;img src=x&gt; &amp; Co (5.0 GB)"
        in checks[0]
    )
    assert "<img" not in checks[0]


async def test_view_layouts(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Empty platforms last, no calendar, and filters with their recommendations."""
    await setup(hass, entry)
    console = find_entity(hass, entry, "sensor", "console", "new_games")
    hass.states.async_set(console, "0", hass.states.get(console).attributes)
    views = {v["path"]: v for v in generate(hass, tmp_path)["dashboard"]["views"]}

    # The console has no new games this time: its column moves behind those with games;
    # the empty ones keep their order among themselves.
    headings = [s["cards"][0].get("heading") for s in views["new"]["sections"] if s["cards"]]
    order = [h.removeprefix("Neu: ") for h in headings if h and h.startswith("Neu: ")]
    counts = {
        name: hass.states.get(find_entity(hass, entry, "sensor", platform, "new_games")).state
        for platform, name in (("console", "Konsole"), ("pc", "PC"), ("ea_play", "EA Play"))
    }
    assert counts["PC"] != "0"
    filled = [name for name in order if counts.get(name) != "0"]
    assert order == [*filled, *[name for name in order if counts.get(name) == "0"]]
    assert order.index("PC") < order.index("Konsole")
    # The badges follow the columns.
    badges = [b["name"].removeprefix("Neu: ") for b in views["new"]["badges"]]
    assert badges[: len(order)] == order

    upcoming = [c["type"] for s in views["upcoming"]["sections"] for c in s["cards"]]
    assert "calendar" not in upcoming

    # Three lists in equal parts of the width.
    assert views["upcoming"]["max_columns"] == 3
    assert all("column_span" not in s for s in views["upcoming"]["sections"][:-1])

    discover = views["discover"]
    filters, recommendations, *others, footer = discover["sections"]
    # The filters and the recommendations are bars over the whole width, each filter tile one
    # column of the view wide; below them the popular lists and the catalog, a column each.
    assert discover["max_columns"] == 3
    assert filters["column_span"] == recommendations["column_span"] == 3
    assert [s.get("column_span") for s in others] == [None, None, None]
    # It filters only the recommendations, and says so.
    assert filters["cards"][0]["heading"] == "Filter für Empfehlungen"
    tiles = filters["cards"][1:]
    assert len(tiles) == 3  # genre, platform, cloud
    assert all(t["type"] == "tile" and t["name"] == {"type": "entity"} for t in tiles)
    assert all(t["grid_options"] == {"columns": 12} for t in tiles)
    # The cloud switch is one row high, with its toggle beside the name.
    assert [t["features_position"] for t in tiles] == ["bottom", "bottom", "inline"]
    assert recommendations["cards"][1]["kind"] == "recommendations"
    assert recommendations["cards"][1]["grid_options"] == {"columns": "full"}
    # Twenty a page on every screen; the card pages through all that match, and the page
    # wraps into as many rows as it needs: no band that scrolls sideways.
    assert recommendations["cards"][1]["page_size"] == 20
    assert "rows" not in recommendations["cards"][1]
    grid = generate(hass, tmp_path, config={"layout": "grid"})["dashboard"]["views"]
    covers = next(v for v in grid if v["path"] == "discover")["sections"][1]["cards"][1]
    assert (covers["layout"], covers["page_size"]) == ("grid", 20)
    assert footer["column_span"] == 3
    assert footer["cards"][0]["type"] == "custom:xbox-game-pass-support"


async def test_game_dialog(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """The dialog shows trailer, screenshots and text, escaped, and copes without details."""
    await setup(hass, entry)
    dialog = generate(hass, tmp_path)["dialog"]

    done = dialog["done"]
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; mehr" in done
    assert "<script>" not in done
    assert "javascript:" not in done
    # With hls.js the trailer waits behind a play button of its own: no controls, no player
    # attached before the tap (the phone controls of Chromium would spin for ever).
    assert re.search(
        r'<figure class="slide"><video preload="none" playsinline '
        r'data-hls="https://cdn\.trailers\.xboxservices\.com/[^"]+" poster="[^"]+" '
        r'aria-label="[^"]+"></video><button class="play" type="button" data-action="play" '
        r'aria-label="[^"]+ abspielen"><span><ha-icon icon="mdi:play"></ha-icon></span>'
        r"</button></figure>",
        done,
    )
    native = dialog["native"]
    assert (
        '<video controls preload="none" playsinline src="https://cdn.trailers.xboxservices.com/'
        in native
    )
    assert "<video" not in dialog["no_video"]
    assert "apps.1.shot?w=2560 2560w" in done
    assert '<span class="counter">1 / 2</span>' in done
    assert "id Software" in done and "Bethesda Softworks" in done
    assert 'href="https://www.xbox.com/de-de/games/store/test/9TEST"' in done
    assert f'<h2 id="xgp-title">{dialog["game"]}</h2>' in done
    # The plans from the smallest to the largest, as buttons in their colours, and the
    # smallest one as a tag.
    plans = re.search(r"<dt>In den Abos</dt><dd>(.*?)</dd>", done)
    assert plans
    tiers = re.findall(r'<span class="chip tier (\w+)">([^<]+)</span>', plans.group(1))
    assert tiers and tiers[-1] == ("ultimate", "Ultimate")
    order = ["essential", "premium", "pc_game_pass", "ultimate"]
    assert [key for key, _ in tiers] == sorted((key for key, _ in tiers), key=order.index)
    assert re.search(
        r'<span class="chip tier (essential|premium|pc_game_pass|both|ultimate)">'
        r"(ab \w[\w ]*|nur Ultimate|Ultimate / PC Game Pass)<",
        done,
    )
    # The rating as stars, the genres and platforms as buttons.
    assert re.search(
        r'<dt>Wertung</dt><dd><span class="rating" role="img" aria-label="[\d,]+ von 5 Sternen">'
        r'<span class="stars"><span class="on" style="width:\d+%">★★★★★</span>',
        done,
    )
    playable = re.search(r"<dt>Spielbar auf</dt><dd>(.*?)</dd>", done)
    assert playable, done
    # Devices with an icon where Home Assistant has one; a handheld stays text.
    assert playable[1].startswith('<span class="pills"><span class="chip">'), playable[1]
    assert '<ha-icon class="picon" icon="mdi:microsoft-xbox"></ha-icon>Xbox' in playable[1], (
        playable[1]
    )
    assert '<span class="chip">Shooter</span>' in done
    assert 'data-action="watch" aria-pressed="false"' in done
    assert ">Merken</button>" in done

    assert "Details werden geladen" in dialog["loading"]
    failed = dialog["failed"]
    assert "konnten gerade nicht geladen werden" in failed
    assert "<video" not in failed and "counter" not in failed
    assert '<figure class="slide"><img src="https://store-images.s-microsoft.com/' in failed


async def test_reminders_in_the_dashboard(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Bells in the lists, the watchlist, and buttons with hints in the dialog."""
    await setup(hass, entry)
    await entry.runtime_data.async_set_reminder(ARMATUS, "pc", True)
    await hass.async_block_till_done()
    result = generate(hass, tmp_path)

    upcoming = next(v for v in result["dashboard"]["views"] if v["path"] == "upcoming")
    headings = [c["heading"] for c in cards({"views": [upcoming]}) if c["type"] == "heading"]
    assert headings[:3] == ["Kommt demnächst", "Merkliste", "Verlässt bald den Game Pass"]
    by_kind = {item["kind"]: item for item in result["lists"]}
    assert by_kind["reminders"]["count"] == 1
    assert "Armatus" in by_kind["reminders"]["html"]
    assert "<b>🔔 PC</b> · 07.01.2027" in by_kind["reminders"]["html"]
    assert "<b>🔔 PC</b>" in by_kind["coming"]["html"]
    assert "🔖" not in by_kind["coming"]["html"]  # the bell says it already

    remind = result["remind"]
    assert "🔔" not in remind["console"]  # the reminder is for PC
    assert "<b>🔔</b>" in remind["pc"]
    assert remind["game"] == "Armatus"
    assert remind["platforms"] == ["console", "pc"]
    loading = remind["loading"]
    assert 'data-platform="console" aria-pressed="false"' in loading
    assert 'data-platform="pc" aria-pressed="true"' in loading
    assert "Erinnern, sobald es da ist" in loading
    assert "note hint" not in loading  # no hint before the status is known
    assert "Noch gibt es keine" in remind["none"]
    assert "redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com" in remind["none"]
    assert "Für PC hört noch keine zu" in remind["some"]
    assert 'href="/config/repairs" data-action="navigate"' in remind["outdated"]
    assert "note hint" not in remind["all"]
    assert 'data-platform="pc" aria-pressed="true" disabled' in remind["busy"]
    assert "Fehler &lt;b&gt;" in remind["busy"]
    # Reminded is watched: the watch button is pressed, above the bells.
    assert re.search(
        r'<div class="remind"><div class="remind-row"><button class="toggle" type="button" '
        r'data-action="watch" aria-pressed="true">.*?Gemerkt</button>.*'
        r"Erinnern, sobald es da ist",
        remind["dialog"],
    )


async def test_watchlist_in_the_dashboard(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Watched games: their state in the watchlist, a bookmark elsewhere, notes in the dialog."""
    await setup(hass, entry)
    coordinator = entry.runtime_data
    await coordinator.async_set_watch(ARMATUS, True)
    await coordinator.async_set_watch(HOUSE_FLIPPER, True)
    await coordinator.async_complete_watch(ARMATUS, True)
    await hass.async_block_till_done()
    result = generate(hass, tmp_path)

    assert result["plan"] == "ultimate"
    by_kind = {item["kind"]: item for item in result["lists"]}
    watchlist = by_kind["reminders"]["html"]
    # Open games first: the leaving one, then the ticked-off one.
    assert watchlist.index("House Flipper") < watchlist.index("Armatus")
    assert "noch 14 Tage · bis 01.01.2027" in watchlist
    assert '<button class="game done"' in watchlist
    assert "✓ erledigt · 07.01.2027" in watchlist
    assert "🔖" in by_kind["leaving"]["html"]
    assert "🔖" not in watchlist

    flipper = result["watch"]["House Flipper"]
    assert flipper["status"] == "Verlässt den Game Pass am 01.01.2027 (noch 14 Tage)"
    assert 'data-action="watch" aria-pressed="true"' in flipper["loading"]
    assert "Erinnern" not in flipper["loading"]  # no bells for a game that is there
    # What it brings, once an automation is known to send it.
    assert "Abgang" not in flipper["loading"]
    assert "und 3 Tage vorher" in flipper["all"]
    assert "und einen Tag vorher" in flipper["one_day"]
    assert "sobald Microsoft den Abgang ankündigt.</span>" in flipper["no_days"]
    assert "note hint" not in flipper["all"]
    assert "note hint" not in flipper["no_days"]  # one platform is enough
    assert "Noch verschickt keine sie" in flipper["none"]
    assert "Noch verschickt keine sie" in flipper["silent"]
    assert "Abgang" not in flipper["silent"]
    # An automation for EA Play only does not send the departures of a console and PC game.
    assert "Abgang" not in flipper["other_platform"]
    # With bells as well, one hint is enough: the one of the reminders.
    armatus = result["watch"]["Armatus"]
    assert armatus["none"].count("note hint") == 1
    assert "Noch gibt es keine" in armatus["none"]
    assert 'href="/config/repairs"' in flipper["outdated"]
    assert 'aria-pressed="false"' in flipper["unwatched"]
    assert ">Merken</button>" in flipper["unwatched"]
    assert "Abgang" not in flipper["unwatched"]

    assert result["plans"] == {
        "essential": "essential",
        "premium": "premium",
        "pc_only": "pc_game_pass",
        "both": "both",
        "ea_play": "both",
        "ultimate": "ultimate",
        "console_only": "ultimate",  # PC Game Pass does not bring it to the console
        "ubisoft": "ultimate",
        "gone": None,
    }
    text = "\n".join(item["html"] for item in result["lists"])
    # From the rating on, a line of its own: stars and platforms with their icons; then plan
    # and cloud as buttons on the next line, so they never wrap apart.
    assert re.search(
        r'<span class="details meta"><span class="rating" role="img" '
        r'aria-label="[\d,]+ von 5 Sternen">.*?</span> [\d,]+</span>\u00a0· '
        r'<span class="platform"><ha-icon class="picon" icon="mdi:microsoft-xbox"></ha-icon>'
        r'Konsole</span>\u00a0\+ <span class="platform"><ha-icon class="picon" icon="mdi:monitor">'
        r"</ha-icon>PC</span></span>"
        r'<span class="details tags"><span class="tag tier (premium|ultimate|both|pc_game_pass)">'
        r"(ab \w[\w ]*|nur Ultimate|Ultimate / PC Game Pass)</span>"
        r'(<span class="tag cloud"><ha-icon icon="mdi:cloud"></ha-icon>Cloud</span>)?</span>',
        text,
    )
    assert '<span class="tag cloud"><ha-icon icon="mdi:cloud"></ha-icon>Cloud</span>' in text
    assert "★ " not in text  # the stars stand for the rating


async def test_no_plan_tags_with_essential(
    hass: HomeAssistant, catalog: FakeCatalog, tmp_path: Path
) -> None:
    """With Essential every game in the lists is in it: no tags."""
    entry = make_entry(tier="essential", platforms=["console", "pc"])
    await setup(hass, entry)
    result = generate(hass, tmp_path)
    assert result["plan"] == "essential"
    assert "tier " not in "\n".join(item["html"] for item in result["lists"])


async def test_dashboard_in_english_without_xbox(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """English texts; no Xbox view without the Xbox integration."""
    await setup(hass, entry)
    result = generate(hass, tmp_path, language="en", config={"layout": "grid"})
    dashboard = result["dashboard"]
    assert [view["title"] for view in dashboard["views"]] == [
        "New",
        "Coming & going",
        "Discover",
        "Search",
    ]
    game_cards = [
        c
        for c in cards(dashboard)
        if c["type"] in {"custom:xbox-game-pass-games", "custom:xbox-game-pass-search"}
    ]
    assert len(game_cards) > 1 and all(card.get("layout") == "grid" for card in game_cards)
    text = "\n".join(item["html"] for item in result["lists"])
    assert "14 days left" in text


@pytest.mark.parametrize(
    ("language", "views", "watch"),
    [
        ("fr", ["Nouveautés", "Arrivées et départs", "Découvrir", "Recherche"], "Liste de suivi"),
        ("es", ["Novedades", "Llegadas y salidas", "Descubrir", "Buscar"], "Lista de seguimiento"),
        ("it", ["Novità", "Arrivi e partenze", "Scopri", "Cerca"], "Giochi seguiti"),
        (
            "es-419",
            ["Novedades", "Llegadas y salidas", "Descubrir", "Buscar"],
            "Lista de seguimiento",
        ),
    ],
)
async def test_dashboard_in_other_languages(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    tmp_path: Path,
    language: str,
    views: list[str],
    watch: str,
) -> None:
    """French, Spanish and Italian views; a regional language uses its base."""
    await setup(hass, entry)
    result = generate(hass, tmp_path, language=language)
    assert [view["title"] for view in result["dashboard"]["views"]] == views
    headings = json.dumps(result["dashboard"], ensure_ascii=False)
    assert watch in headings


async def test_texts_of_every_language(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Every language has the English texts, with the same placeholders."""
    await setup(hass, entry)
    result = generate(hass, tmp_path, language="en")
    texts = result["texts"]
    assert set(texts) == {"en", "de", "fr", "es", "it"}

    def flat(tree: Any, prefix: str = "") -> dict[str, str]:
        if isinstance(tree, dict):
            return {
                k: v
                for key, value in tree.items()
                for k, v in flat(value, f"{prefix}{key}.").items()
            }
        return {prefix.rstrip("."): str(tree)}

    english = flat(texts["en"])
    for language in ("de", "fr", "es", "it"):
        other = flat(texts[language])
        assert set(other) == set(english), language
        for key, text in english.items():
            assert set(re.findall(r"\{(\w+)\}", other[key])) == set(
                re.findall(r"\{(\w+)\}", text)
            ), (
                language,
                key,
            )
    # One day left is said in the singular.
    assert result["days"] == {"3": "3 days left", "1": "1 day left", "0": "last day"}


async def test_dashboard_of_other_plans(
    hass: HomeAssistant, catalog: FakeCatalog, tmp_path: Path
) -> None:
    """Ubisoft+ Classics gets its own section; PC Game Pass has no cloud filter."""
    entry = make_entry(platforms=["console", "pc", "ea_play", "ubisoft"])
    await setup(hass, entry)
    dashboard = generate(hass, tmp_path)["dashboard"]
    headings = [c["heading"] for c in cards(dashboard) if c["type"] == "heading"]
    assert "Neu: Ubisoft+ Classics" in headings
    tiles = [c.get("name") for c in cards(dashboard) if c["type"] == "tile"]
    assert "Ubisoft+ Classics" in tiles
    await hass.config_entries.async_unload(entry.entry_id)

    pc = make_entry(tier="pc_game_pass", platforms=["pc", "ea_play"])
    pc.add_to_hass(hass)
    await hass.config_entries.async_setup(pc.entry_id)
    await hass.async_block_till_done()
    dashboard = generate(hass, tmp_path, config={"entry_id": pc.entry_id})["dashboard"]
    entities = [str(c.get("entity", "")) for c in cards(dashboard)]
    assert not [e for e in entities if "cloud" in e]
    headings = [c["heading"] for c in cards(dashboard) if c["type"] == "heading"]
    assert "Neu: Konsole" not in headings and "Neu: PC" in headings


async def test_dashboard_before_setup(hass: HomeAssistant, tmp_path: Path) -> None:
    """Without the integration the dashboard explains how to set it up."""
    dashboard = generate(hass, tmp_path)["dashboard"]
    assert len(dashboard["views"]) == 1
    markdown = next(card for card in cards(dashboard) if card["type"] == "markdown")
    assert "config_flow_start/?domain=xbox_game_pass" in markdown["content"]


async def test_search_page(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """One card as wide as the view; filters with numbers, chips for the chosen values."""
    await setup(hass, entry)
    filters = {"platform": ["pc"], "genre": ["Shooter"], "rating": ["4", "4.5"]}
    answer = catalog_search(entry.runtime_data, filters=filters)
    assert answer["total"] > 0
    whole = catalog_search(entry.runtime_data)
    result = generate(hass, tmp_path, search={"answer": answer, "filters": filters, "whole": whole})
    view = next(v for v in result["dashboard"]["views"] if v["path"] == "search")
    assert (view["title"], view["icon"]) == ("Suche", "mdi:magnify")
    main, footer = view["sections"]
    assert main["column_span"] == view["max_columns"] == footer["column_span"]
    (card,) = main["cards"]
    assert card["type"] == "custom:xbox-game-pass-search"
    assert card["grid_options"] == {"columns": "full"}
    # Its sensor changes whenever the data does; the recommendations follow the details, too.
    assert card["entity"] == find_entity(hass, entry, "sensor", "all", "recommendations")
    grid = generate(hass, tmp_path, config={"layout": "grid", "search": True})["dashboard"]
    assert next(c for c in cards(grid) if c["type"] == card["type"])["layout"] == "grid"
    off = generate(hass, tmp_path, config={"search": False})["dashboard"]
    assert "search" not in [v["path"] for v in off["views"]]

    search = result["search"]
    facets = search["facets"]
    # Every filter that has values, as a group that opens; the first ones open.
    groups = re.findall(r'<details class="group" data-group="(\w+)"( open)?>', facets)
    assert [g for g, _ in groups] == [g for g in SEARCH_GROUPS if g in answer["facets"]]
    opened = {g for g, is_open in groups if is_open}
    assert {"platform", "status", "genre", "rating"} <= opened  # rating: a value is chosen
    assert "publisher" not in opened
    assert '<summary data-group="genre"><span>Genre</span><span class="badge">1</span>' in facets
    # Values by their place in the answer, pressed when chosen, with their numbers.
    genre = answer["facets"]["genre"]
    shooter = next(i for i, (value, _) in enumerate(genre) if value == "Shooter")
    assert re.search(
        rf'<button type="button" class="opt" data-group="genre" data-index="{shooter}" '
        rf'aria-pressed="true"><span class="label">Shooter</span><span class="n">'
        rf"{genre[shooter][1]}</span></button>",
        facets,
    )
    # A small filter shows a value no game has, but it cannot be pressed.
    empty = [i for i, (_, n) in enumerate(answer["facets"]["status"]) if n == 0]
    for index in empty:
        assert f'data-group="status" data-index="{index}" aria-pressed="false" disabled' in facets
    # The names of values as people read them.
    labels = search["labels"]
    assert labels["platform"] == ["Konsole", "PC", "EA Play"]
    assert labels["status"][0] == "Jetzt spielbar"
    assert "Day One" in " ".join(labels["flags"])
    assert search["prices"][0] == "Kostenlos"
    assert all("€" in label for label in search["prices"][1:])
    assert search["titles"]["device"] == "Spielbar auf"

    # With filters set, a long filter leaves out the values no game would show.
    genres = facets.split('data-group="genre"', 1)[1].split("</details>", 1)[0]
    shown = sum(1 for _, n in genre if n > 0)
    assert genres.count('class="opt"') == shown < len(genre)

    # A long filter shows the first twelve, a button for the rest, and a box to narrow it.
    many = search["many"]
    assert many, "no filter with more than twelve values in the fixtures"

    def group_of(html: str) -> str:
        return html.split(f'data-group="{many}"', 1)[1].split("</details>", 1)[0]

    part = group_of(search["long"])
    with_games = sum(1 for _, n in whole["facets"][many] if n > 0)
    assert f'<input type="search" class="narrow" data-group="{many}"' in search["long"]
    assert part.count('class="opt"') == 12
    assert (
        f'<button type="button" class="more" data-group="{many}">Alle {with_games} zeigen</button>'
        in part
    )
    expanded = group_of(search["expanded"])
    assert expanded.count('class="opt"') == with_games
    assert ">Weniger zeigen</button>" in expanded
    narrowed = group_of(search["narrowed"])
    assert 0 < narrowed.count('class="opt"') < with_games
    assert 'class="more"' not in narrowed
    assert f'value="{search["narrow"]}"' in narrowed

    # Closed when closed by hand, even with a value chosen.
    assert '<details class="group" data-group="platform">' in search["closed"]

    # A chip per chosen value, each to remove it, and one to remove all.
    active = search["active"]
    assert active.count('class="chosen"') == 4
    assert 'aria-label="Filter PC entfernen"' in active
    assert active.endswith('<button type="button" class="reset">Filter zurücksetzen</button>')

    # The games like the other lists, with the platform tag.
    games = search["games"]
    assert len(re.findall(r'<button class="game[^"]*" type="button"', games)) == len(
        answer["games"]
    )
    assert answer["games"][0]["title"].split(":")[0] in games


FOOTER = {
    "type": "grid",
    "cards": [{"type": "custom:xbox-game-pass-support", "grid_options": {"columns": "full"}}],
}


async def test_support_footer(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Every view ends in a footer as wide as the view, with the two links to support."""
    await setup(hass, entry)
    result = generate(hass, tmp_path, config={"max_columns": 3})
    views = result["dashboard"]["views"]
    assert len(views) >= 3
    for view in views:
        assert view["sections"][-1] == {**FOOTER, "column_span": 3}
        assert FOOTER["cards"][0] not in [c for s in view["sections"][:-1] for c in s["cards"]]
    support = result["support"]
    assert 'href="https://github.com/sponsors/DarthSonic" target="_blank"' in support
    assert 'href="https://ko-fi.com/darthsonic" target="_blank"' in support
    assert "Auf GitHub sponsern" in support and "Auf Ko-fi unterstützen" in support
    assert "<img" not in support  # drawn here, nothing loaded from other sites
    # The footer is not offered in the card picker.
    assert [card["type"] for card in result["cards"]] == [
        "xbox-game-pass-games",
        "xbox-game-pass-search",
    ]

    english = generate(hass, tmp_path, language="en")
    assert "Sponsor me on GitHub" in english["support"]
    assert "Support me on Ko-fi" in english["support"]

    # It can be left out.
    dashboard = generate(hass, tmp_path, config={"sponsor": False})["dashboard"]
    assert not [c for c in cards(dashboard) if c["type"] == "custom:xbox-game-pass-support"]


async def test_support_footer_before_setup(hass: HomeAssistant, tmp_path: Path) -> None:
    """Also the page that explains the setup has the footer."""
    dashboard = generate(hass, tmp_path)["dashboard"]
    assert dashboard["views"][0]["sections"][-1] == {**FOOTER, "column_span": 4}
