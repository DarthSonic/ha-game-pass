"""Questions to Assist: the blueprint, answered by the built-in conversation agent."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any

import pytest
from homeassistant.components import conversation
from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import FakeCatalog, make_entry
from .test_init import setup

ROOT = Path(__file__).parent.parent
ASSIST = ROOT / "blueprints" / "automation" / "xbox_game_pass" / "game_pass_assist.yaml"


async def use_assist(hass: HomeAssistant, **inputs: Any) -> None:
    """An automation made from the Assist blueprint, and the built-in agent."""
    folder = Path(hass.config.path("blueprints", "automation", "xbox_game_pass"))
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(ASSIST, folder / ASSIST.name)
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "conversation", {})
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "game_pass_assist",
                "alias": "Game Pass Assist",
                "use_blueprint": {"path": f"xbox_game_pass/{ASSIST.name}", "input": inputs},
            }
        },
    )
    await hass.async_block_till_done()


async def ask(hass: HomeAssistant, text: str, language: str) -> str:
    """The spoken answer of Assist."""
    result = await conversation.async_converse(hass, text, None, Context(), language)
    return result.response.speech["plain"]["speech"]


COMING_EN = (
    "Coming to Game Pass: Armatus on January 7, Nubby's Number Factory on January 13, "
    "STRANGER THAN HEAVEN on January 14, Witchbrook on January 28 and Tropico 7 on "
    "January 28. And one more."
)
NEW_DE = (
    "Neu im Game Pass: DOOM Eternal: The Ancient Gods, Part Two, DOOM Eternal: The Ancient "
    "Gods - Part One, Doki Doki Literature Club Plus!, BioShock: Legacy Edition und "
    "BioShock 2: Legacy Edition."
)


@pytest.mark.parametrize(
    ("language", "question", "answer"),
    [
        ("en", "What is coming to Game Pass", COMING_EN),
        (
            "en",
            "What's leaving Game Pass soon?",
            "Leaving Game Pass soon: House Flipper on January 1, Arkheron (Game Preview) on "
            "January 1 and TRIALS of MANA on January 1.",
        ),
        (
            "en",
            "Is Armatus on Game Pass?",
            "Armatus comes to Game Pass on January 7, for console and PC.",
        ),
        (
            "en",
            "Is House Flipper on Game Pass?",
            "House Flipper is on Game Pass, on console and PC, but only until January 1.",
        ),
        ("en", "Is Zelda on Game Pass?", "I can't find a game called Zelda on Game Pass."),
        ("de", "Was ist neu im Game Pass?", NEW_DE),
        ("de", "Gibt es was Neues im Game Pass?", NEW_DE),
        ("de", "Was ist neu auf Game Pass?", NEW_DE),
        (
            "de",
            "Ist House Flipper im Game Pass?",
            "House Flipper ist im Game Pass, auf Konsole und PC, aber nur noch bis zum 1. Januar.",
        ),
        (
            "de",
            "Ist House Flipper auf dem Game Pass?",
            "House Flipper ist im Game Pass, auf Konsole und PC, aber nur noch bis zum 1. Januar.",
        ),
        (
            "de",
            "Gibt es House Flipper im Game Pass?",
            "House Flipper ist im Game Pass, auf Konsole und PC, aber nur noch bis zum 1. Januar.",
        ),
        (
            "de",
            "Kann ich House Flipper bei Game Pass spielen?",
            "House Flipper ist im Game Pass, auf Konsole und PC, aber nur noch bis zum 1. Januar.",
        ),
        (
            "fr",
            "Quels jeux quittent le Game Pass ?",
            "Quittent bientôt le Game Pass : House Flipper le 1er janvier, Arkheron (Game "
            "Preview) le 1er janvier et TRIALS of MANA le 1er janvier.",
        ),
        (
            "fr",
            "Est-ce que Armatus est dans le Game Pass ?",
            "Armatus arrive dans le Game Pass le 7 janvier, sur console et PC.",
        ),
        (
            "es",
            "¿House Flipper está en Game Pass?",
            "House Flipper está en Game Pass, en consola y PC, pero solo hasta el 1 de enero.",
        ),
        (
            "es",
            "¿Qué llega a Game Pass?",
            "Llegan a Game Pass: Armatus el 7 de enero, Nubby's Number Factory el 13 de enero, "
            "STRANGER THAN HEAVEN el 14 de enero, Witchbrook el 28 de enero y Tropico 7 el 28 "
            "de enero. Y uno más.",
        ),
        (
            "it",
            "House Flipper è nel Game Pass?",
            "House Flipper è nel Game Pass, su console e PC, ma solo fino al 1º gennaio.",
        ),
        (
            "it",
            "Cosa arriva nel Game Pass?",
            "In arrivo nel Game Pass: Armatus il 7 gennaio, Nubby's Number Factory il 13 "
            "gennaio, STRANGER THAN HEAVEN il 14 gennaio, Witchbrook il 28 gennaio e Tropico 7 "
            "il 28 gennaio. E un altro.",
        ),
        # Latin American Spanish answers in Spanish.
        (
            "es-419",
            "¿Está Zelda en Game Pass?",
            "No encuentro ningún juego llamado Zelda en Game Pass.",
        ),
    ],
)
async def test_assist_answers(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    language: str,
    question: str,
    answer: str,
) -> None:
    """Lists with dates, a search, and an unknown game, in every language."""
    await setup(hass, entry)
    await use_assist(hass)
    assert await ask(hass, question, language) == answer


@pytest.mark.parametrize(
    ("language", "questions", "start"),
    [
        (
            "en",
            [
                "What's new on Game Pass?",
                "what is new in the Xbox Game Pass",
                "What are the new games on Game Pass?",
                "Latest games on Gamepass",
                "What was added to Game Pass recently?",
            ],
            "New on Game Pass: ",
        ),
        ("en", ["Which games are coming to Game Pass soon?"], "Coming to Game Pass: "),
        (
            "en",
            ["What games are leaving Game Pass?", "What leaves Game Pass soon?"],
            "Leaving Game Pass soon: ",
        ),
        (
            "de",
            [
                "Was gibt es Neues im Game Pass?",
                "Welche Spiele sind neu im Xbox Game Pass?",
                "Neue Spiele im Game Pass",
                "Was gibt es Neues auf dem Game Pass?",
                "Welche Spiele sind neu bei Game Pass?",
                "Neue Spiele auf Game Pass",
                "Was kam neu auf den Game Pass?",
                # "Gibt es {title} im Game Pass" catches these; they still ask for the new games.
                "Gibt es Neues im Game Pass?",
                "Gibt es etwas Neues bei Game Pass?",
                "Gibt es neue Spiele auf dem Game Pass?",
                "Gibt es Neuigkeiten im Game Pass?",
                "Gibt es heute was Neues im Game Pass?",
            ],
            "Neu im Game Pass: ",
        ),
        (
            "de",
            [
                "Was kommt bald in den Game Pass?",
                "Welche Spiele kommen demnächst in den Game Pass?",
                "Was erscheint im Game Pass?",
                "Was kommt auf den Game Pass?",
                "Welche Spiele kommen bald zu Game Pass?",
                "Was erscheint demnächst bei Game Pass?",
                "Gibt es bald neue Spiele im Game Pass?",
            ],
            "Bald im Game Pass: ",
        ),
        (
            "de",
            [
                "Was verlässt bald den Game Pass?",
                "Welche Spiele verlassen den Game Pass?",
                "Was fliegt aus dem Game Pass?",
                "Was verlässt Game Pass?",
                "Welche Spiele gehen bald vom Game Pass?",
            ],
            "Verlassen bald den Game Pass: ",
        ),
        (
            "fr",
            [
                "Quoi de neuf sur le Game Pass ?",
                "Qu'est-ce qu'il y a de nouveau dans le Game Pass ?",
                "Quelles sont les nouveautés du Game Pass ?",
                "Y a-t-il du nouveau dans le Game Pass ?",
            ],
            "Nouveau dans le Game Pass : ",
        ),
        (
            "fr",
            [
                "Quels jeux arrivent bientôt dans le Game Pass ?",
                "Quels sont les prochains jeux du Game Pass ?",
            ],
            "Bientôt dans le Game Pass : ",
        ),
        (
            "fr",
            ["Qu'est-ce qui quitte le Game Pass ?", "Quels jeux vont quitter le Game Pass ?"],
            "Quittent bientôt le Game Pass : ",
        ),
        (
            "es",
            [
                "¿Qué juegos nuevos hay en Game Pass?",
                "Novedades de Game Pass",
                "que hay nuevo en el game pass",
            ],
            "Novedades en Game Pass: ",
        ),
        (
            "es",
            ["¿Qué juegos llegan pronto a Game Pass?", "¿Qué viene al Game Pass?"],
            "Llegan a Game Pass: ",
        ),
        (
            "es",
            ["¿Qué sale de Game Pass?", "¿Qué juegos se van del Game Pass?"],
            "Salen pronto de Game Pass: ",
        ),
        (
            "it",
            ["Quali sono le novità del Game Pass?", "Che cosa c'è di nuovo sul Game Pass?"],
            "Novità nel Game Pass: ",
        ),
        (
            "it",
            ["Quali giochi arriveranno nel Game Pass?", "Cosa sta per arrivare nel Game Pass?"],
            "In arrivo nel Game Pass: ",
        ),
        (
            "it",
            ["Cosa esce dal Game Pass?", "Quali giochi lasciano presto il Game Pass?"],
            "Lasciano presto il Game Pass: ",
        ),
    ],
)
async def test_assist_understands(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    language: str,
    questions: list[str],
    start: str,
) -> None:
    """Other ways to ask the same question."""
    await setup(hass, entry)
    await use_assist(hass)
    for question in questions:
        assert (await ask(hass, question, language)).startswith(start), question


async def test_assist_several_games(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A title that fits more than one game names them."""
    await setup(hass, entry)
    await use_assist(hass)
    answer = await ask(hass, "Ist BioShock im Game Pass?", "de")
    assert answer.startswith("Dazu passen mehrere Spiele: BioShock")
    assert " und BioShock" in answer


async def test_assist_one_platform_and_fewer_games(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The inputs: the PC list only, two titles named."""
    await setup(hass, entry)
    await use_assist(hass, platform="pc", games=2)
    answer = await ask(hass, "What's new on Game Pass?", "en")
    assert answer.startswith("New on Game Pass: DOOM Eternal: The Ancient Gods, Part Two (PC) and ")
    assert answer.endswith(" more.")


async def test_assist_without_the_integration(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Without a loaded entry Assist says so instead of failing."""
    entry = make_entry()
    await setup(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    await use_assist(hass)
    assert await ask(hass, "Was kommt in den Game Pass?", "de") == (
        "Der Game Pass lässt sich gerade nicht abfragen."
    )


@pytest.mark.parametrize("skip_condition", [False, True])
async def test_assist_run_by_hand(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    skip_condition: bool,
) -> None:
    """Run in the editor, with or without its condition, the automation logs no error."""
    await setup(hass, entry)
    await use_assist(hass)
    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": "automation.game_pass_assist", "skip_condition": skip_condition},
        blocking=True,
    )
    await hass.async_block_till_done()
    state = hass.states.get("automation.game_pass_assist")
    assert state is not None and state.state == "on"
    errors = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors == []
