"""Every language has the same texts as English, with the same placeholders."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util.yaml import load_yaml

from custom_components.xbox_game_pass.const import CALENDAR_TEXT, WATCH_TEXT

ROOT = Path(__file__).parent.parent
TRANSLATIONS = ROOT / "custom_components" / "xbox_game_pass" / "translations"
BLUEPRINT = ROOT / "blueprints" / "automation" / "xbox_game_pass" / "game_pass_news.yaml"
ASSIST = ROOT / "blueprints" / "automation" / "xbox_game_pass" / "game_pass_assist.yaml"

# The languages besides English; Latin American Spanish is a copy of Spanish.
LANGUAGES = ("de", "fr", "es", "it")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def flatten(tree: Any, prefix: str = "") -> dict[str, str]:
    """Texts of a nested dictionary by their dotted keys."""
    if isinstance(tree, dict):
        flat: dict[str, str] = {}
        for key, value in tree.items():
            flat.update(flatten(value, f"{prefix}{key}."))
        return flat
    return {prefix.rstrip("."): str(tree)}


def assert_same_texts(english: dict[str, str], other: dict[str, str]) -> None:
    """The same keys, and every text with the placeholders of the English one."""
    assert set(other) == set(english)
    for key, text in english.items():
        assert set(PLACEHOLDER.findall(other[key])) == set(PLACEHOLDER.findall(text)), key
        assert bool(other[key].strip()) == bool(text.strip()), key


def translation(language: str) -> dict[str, str]:
    """The integration's translation file of a language, flattened."""
    return flatten(json.loads((TRANSLATIONS / f"{language}.json").read_text("utf-8")))


@pytest.mark.parametrize("language", [*LANGUAGES, "es-419"])
def test_integration_translations(language: str) -> None:
    """Options, entities, repairs and errors are translated completely."""
    assert_same_texts(translation("en"), translation(language))


def test_latin_american_spanish_is_spanish() -> None:
    """Home Assistant loads es-419.json for Latin American Spanish, not es.json."""
    spanish = (TRANSLATIONS / "es.json").read_text("utf-8")
    assert (TRANSLATIONS / "es-419.json").read_text("utf-8") == spanish


@pytest.mark.parametrize("texts", [CALENDAR_TEXT, WATCH_TEXT], ids=["calendar", "watchlist"])
def test_plain_texts(texts: dict[str, dict[str, str]]) -> None:
    """Calendar events and to-do items have every language."""
    assert set(texts) == {"en", *LANGUAGES}
    for language in LANGUAGES:
        assert_same_texts(texts["en"], texts[language])


async def test_blueprint_texts(hass: HomeAssistant) -> None:
    """The notification offers exactly the languages it has texts for."""
    blueprint = load_yaml(BLUEPRINT)
    select = blueprint["blueprint"]["input"]["source"]["input"]["language"]["selector"]["select"]
    offered = [option["value"] for option in select["options"]]
    assert offered == ["en", *LANGUAGES]

    template = blueprint["variables"]["texts"]
    texts = {
        language: Template(template, hass).async_render({"language": language})
        for language in offered
    }
    assert texts["en"]["added"] == "New on Game Pass"
    for language in LANGUAGES:
        assert texts[language] != texts["en"]
        assert_same_texts(texts["en"], texts[language])


async def test_assist_blueprint_texts(hass: HomeAssistant) -> None:
    """The answers of Assist exist in every language, with twelve months each.

    Italian adds forms for dates that start with a vowel ("l'8 gennaio").
    """
    blueprint = load_yaml(ASSIST)
    template = blueprint["variables"]["texts"]
    texts = {
        language: Template(template, hass).async_render({"language": language})
        for language in ("en", *LANGUAGES)
    }
    assert texts["en"]["new"] == "New on Game Pass: {games}."
    # An unknown language answers in English.
    assert Template(template, hass).async_render({"language": "nl"}) == texts["en"]
    for language, text in texts.items():
        assert len(text["months"]) == 12, language
        assert set(text["platforms"]) == set(texts["en"]["platforms"]), language
        if language == "en":
            continue
        other = {k: v for k, v in text.items() if k not in ("on_v", "until_v")}
        assert_same_texts(flatten(texts["en"]), flatten(other))
