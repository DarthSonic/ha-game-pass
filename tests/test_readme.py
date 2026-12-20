"""The README in five languages: the same page in each, and a switch between them.

README.md is the English page and the one the Marketplace shows. The others translate it.
These tests keep them the same page: the same sections, links, buttons, pictures, tables
and code, so a change made to one and forgotten in another shows up before a release.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import pytest
from homeassistant.components import conversation
from homeassistant.components.conversation import ConversationInput
from homeassistant.components.conversation.agent_manager import async_get_agent
from homeassistant.components.conversation.default_agent import DefaultAgent
from homeassistant.core import Context, HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import FakeCatalog
from .test_assist import ask, use_assist
from .test_init import setup

ROOT = Path(__file__).parent.parent
REPOSITORY = "https://github.com/DarthSonic/ha-game-pass/blob/main/"
# Each language with its file and its name in its own language, in the order of the switch.
LANGUAGES = {
    "en": ("README.md", "English"),
    "de": ("README.de.md", "Deutsch"),
    "fr": ("README.fr.md", "Français"),
    "es": ("README.es.md", "Español"),
    "it": ("README.it.md", "Italiano"),
}
TRANSLATIONS = [language for language in LANGUAGES if language != "en"]
FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```$", re.MULTILINE | re.DOTALL)
TARGET = re.compile(r"\]\(([^)\s]+)\)")
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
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


def switch(language: str) -> str:
    """The line that leads to the other languages: the page's own one in bold."""
    return " · ".join(
        f"**{name}**" if other == language else f"[{name}]({REPOSITORY}{file})"
        for other, (file, name) in LANGUAGES.items()
    )


def prose(text: str) -> str:
    """The page without its code blocks."""
    return FENCE.sub("", text)


def code(text: str) -> list[tuple[str, list[str]]]:
    """The code blocks, without the text of their comments, which is translated."""
    return [
        (info, [re.sub(r"(^|\s)#.*$", "", line).rstrip() for line in body.splitlines()])
        for info, body in FENCE.findall(text)
    ]


def headings(text: str) -> list[tuple[int, str]]:
    """Level and text of each heading."""
    return [
        (len(match[1]), match[2].strip())
        for match in re.finditer(r"^(#{1,6}) (.+)$", prose(text), re.MULTILINE)
    ]


def slugs(text: str) -> set[str]:
    """The anchors GitHub gives the headings: lower case, no punctuation, - for spaces."""
    seen: Counter[str] = Counter()
    found = set()
    for _, heading in headings(text):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        found.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
        seen[slug] += 1
    return found


def targets(text: str) -> list[str]:
    """Where the links and pictures of the page lead, without the language switch."""
    return TARGET.findall(prose(text).replace(switch_of(text), ""))


def switch_of(text: str) -> str:
    """The switch line of the page, as it is written there."""
    lines = text.splitlines()
    return lines[2] if len(lines) > 2 else ""


def tables(text: str) -> list[tuple[int, int]]:
    """Rows and columns of each table."""
    shapes = []
    rows: list[str] = []
    for line in [*prose(text).splitlines(), ""]:
        if line.startswith("|"):
            rows.append(line)
        elif rows:
            shapes.append((len(rows), len(re.findall(r"(?<!\\)\|", rows[0])) - 1))
            rows = []
    return shapes


def outline(text: str) -> dict[str, object]:
    """What has to be the same on every page."""
    page = prose(text)
    return {
        "heading levels": [level for level, _ in headings(text)],
        "pictures": IMAGE.findall(page),
        "links": Counter(target for target in targets(text) if not target.startswith("#")),
        "links within the page": len([t for t in targets(text) if t.startswith("#")]),
        "comments": re.findall(r"<!--.*?-->", page),
        "callouts": re.findall(r"^> \[!\w+\]$", page, re.MULTILINE),
        "tables": tables(text),
        "code": code(text),
    }


@pytest.mark.parametrize("language", LANGUAGES)
def test_switch_at_the_top(language: str) -> None:
    """Under the title, every page leads to the other four."""
    lines = read(language).splitlines()
    assert lines[0].startswith("# ")
    assert lines[1] == ""
    assert lines[2] == switch(language)
    assert lines[3] == ""


@pytest.mark.parametrize("language", TRANSLATIONS)
def test_same_page(language: str) -> None:
    """A translation has what the English page has, in the same places."""
    english = outline(read("en"))
    translated = outline(read(language))
    for part, value in english.items():
        assert translated[part] == value, part


@pytest.mark.parametrize("language", LANGUAGES)
def test_links_within_the_page(language: str) -> None:
    """A link to a section leads to a heading of the same page."""
    text = read(language)
    anchors = slugs(text)
    for target in targets(text):
        if target.startswith("#"):
            assert unquote(target[1:]) in anchors, target


@pytest.mark.parametrize("language", LANGUAGES)
def test_links_to_files(language: str) -> None:
    """A link into the repository leads to a file that is there, the switch's too."""
    for target in TARGET.findall(prose(read(language))):
        if target.startswith(REPOSITORY):
            target = target.removeprefix(REPOSITORY)
        elif target.startswith(("http://", "https://", "#")):
            continue
        assert (ROOT / unquote(target.split("#")[0])).exists(), target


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
