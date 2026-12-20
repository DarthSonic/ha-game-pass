"""The Assist questions of the README work in every language.

That the five READMEs are the same page, with the language switch under the title and links
that lead somewhere, checks tests/test_repo_consistency.py of the template.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from homeassistant.components import conversation
from homeassistant.components.conversation import ConversationInput
from homeassistant.components.conversation.agent_manager import async_get_agent
from homeassistant.components.conversation.default_agent import DefaultAgent
from homeassistant.core import Context, HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .common import FakeCatalog
from .test_assist import ask, use_assist
from .test_init import setup

ROOT = Path(__file__).parent.parent
# Each language with its file and its name in its own language, as the table heads it.
LANGUAGES = {
    "en": ("README.md", "English"),
    "de": ("README.de.md", "Deutsch"),
    "fr": ("README.fr.md", "Français"),
    "es": ("README.es.md", "Español"),
    "it": ("README.it.md", "Italiano"),
}
FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```$", re.MULTILINE | re.DOTALL)
# The answers of the Assist blueprint start so: new, coming and leaving games.
ANSWERS = {
    "en": ("New on Game Pass: ", "Coming to Game Pass: ", "Leaving Game Pass soon: "),
    "de": ("Neu im Game Pass: ", "Bald im Game Pass: ", "Verlassen bald den Game Pass: "),
    "fr": (
        "Nouveau dans le Game Pass : ",
        "Bientôt dans le Game Pass : ",
        "Quittent bientôt le Game Pass : ",
    ),
    "es": ("Novedades en Game Pass: ", "Llegan a Game Pass: ", "Salen pronto de Game Pass: "),
    "it": ("Novità nel Game Pass: ", "In arrivo nel Game Pass: ", "Lasciano presto il Game Pass: "),
}


def read(language: str) -> str:
    """The README of a language."""
    return (ROOT / LANGUAGES[language][0]).read_text("utf-8")


def prose(text: str) -> str:
    """The page without its code blocks."""
    return FENCE.sub("", text)


@pytest.mark.parametrize("language", LANGUAGES)
async def test_assist_questions(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, language: str
) -> None:
    """The questions in the table of the Assist section get the answer they stand for.

    The table has a column per language, headed by its name, and a row each for the new,
    coming and leaving games and for one game, Starfield.
    """
    lines = prose(read(language)).splitlines()
    first = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("|") and "Game Pass?*" in line.replace(" ?*", "?*")
    )
    header, *rows = [
        [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
        for line in [lines[first - 2], *lines[first : first + 4]]
    ]
    names = {name: other for other, (_, name) in LANGUAGES.items()}
    columns = {index: names[name] for index, name in enumerate(header) if name in names}
    assert "en" in columns.values()
    assert language in columns.values()
    assert all(line.startswith("|") for line in lines[first : first + 4])
    assert not lines[first + 4].startswith("|")
    await setup(hass, entry)
    await use_assist(hass)
    agent = async_get_agent(hass)
    assert isinstance(agent, DefaultAgent)
    for kind, row in enumerate(rows):
        for index, asked in columns.items():
            question = row[index].strip("*")
            result = await agent.async_recognize_sentence_trigger(
                ConversationInput(
                    text=question,
                    context=Context(),
                    conversation_id=None,
                    device_id=None,
                    satellite_id=None,
                    language=asked,
                    agent_id=conversation.HOME_ASSISTANT_AGENT,
                )
            )
            assert result is not None, question
            assert len(result.matched_triggers) == 1, question
            answer = await ask(hass, question, asked)
            if kind < 3:
                assert answer.startswith(ANSWERS[asked][kind]), (question, answer)
            else:
                assert "Starfield" in answer, (question, answer)
