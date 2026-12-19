"""The dashboard strategy: generated with Node.js, templates rendered by Home Assistant."""

from __future__ import annotations

import json
import os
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

from .conftest import FakeCatalog, make_entry
from .test_init import entity_id as find_entity
from .test_init import setup
from .test_reminders import ARMATUS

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


def generate(hass: HomeAssistant, tmp_path: Path, language: str = "de", config: dict | None = None):
    """Run the strategy and the card's HTML builders on the current registries and states."""
    snapshot = tmp_path / "hass.json"
    snapshot.write_text(json.dumps(hass_snapshot(hass, language), default=str), "utf-8")
    details = tmp_path / "details.json"
    details.write_text(json.dumps(DETAILS), "utf-8")
    result = subprocess.run(
        [NODE, str(RUNNER), str(STRATEGY), str(snapshot), json.dumps(config or {}), str(details)],
        capture_output=True,
        text=True,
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
    assert (
        '<video controls preload="none" playsinline data-hls="https://cdn.trailers.xboxservices.com/'
        in done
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
    assert "<dt>In den Abos</dt><dd>Ultimate" in done

    assert "Details werden geladen" in dialog["loading"]
    failed = dialog["failed"]
    assert "konnten gerade nicht geladen werden" in failed
    assert "<video" not in failed and "counter" not in failed
    assert '<figure class="slide"><img src="https://store-images.s-microsoft.com/' in failed


async def test_reminders_in_the_dashboard(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """Bells in the lists, a list of reminders, and buttons with hints in the dialog."""
    await setup(hass, entry)
    await entry.runtime_data.async_set_reminder(ARMATUS, "pc", True)
    await hass.async_block_till_done()
    result = generate(hass, tmp_path)

    upcoming = next(v for v in result["dashboard"]["views"] if v["path"] == "upcoming")
    headings = [c["heading"] for c in cards({"views": [upcoming]}) if c["type"] == "heading"]
    assert headings[:3] == ["Kommt demnächst", "Meine Erinnerungen", "Verlässt bald den Game Pass"]
    by_kind = {item["kind"]: item for item in result["lists"]}
    assert by_kind["reminders"]["count"] == 1
    assert "Armatus" in by_kind["reminders"]["html"]
    assert "<b>🔔 PC</b> · 07.01.2027" in by_kind["reminders"]["html"]
    assert "<b>🔔 PC</b>" in by_kind["coming"]["html"]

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
    assert '<div class="remind"><div class="remind-row">' in remind["dialog"]


async def test_dashboard_in_english_without_xbox(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, tmp_path: Path
) -> None:
    """English texts; no Xbox view without the Xbox integration."""
    await setup(hass, entry)
    result = generate(hass, tmp_path, language="en", config={"layout": "grid"})
    dashboard = result["dashboard"]
    assert [view["title"] for view in dashboard["views"]] == ["New", "Coming & going", "Discover"]
    game_cards = [c for c in cards(dashboard) if c["type"] == "custom:xbox-game-pass-games"]
    assert game_cards and all(card.get("layout") == "grid" for card in game_cards)
    text = "\n".join(item["html"] for item in result["lists"])
    assert "14 days left" in text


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
