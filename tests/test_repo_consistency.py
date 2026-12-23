"""Checks of the repository as a whole, from the template ha-integration-template.

Change them in the template, not here; the checks of this project go into its other test files.
They take the domain and the repository from manifest.json: .copier-answers.yml stays local, out of
Git, so the CI has none.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import pytest
import yaml
from homeassistant.const import __version__ as HA_VERSION

ROOT = Path(__file__).parent.parent
# The integration: the folder of custom_components (HACS manages one per repository).
COMPONENTS = sorted(path.parent for path in ROOT.glob("custom_components/*/manifest.json"))
COMPONENT = COMPONENTS[0]
DOMAIN = COMPONENT.name
_REPOSITORY = re.match(
    r"https://github\.com/[^/#?]+/[^/#?]+",
    json.loads((COMPONENT / "manifest.json").read_text("utf-8")).get("documentation", ""),
)
# The repository on GitHub, as the manifest's documentation link names it.
REPOSITORY = _REPOSITORY[0] if _REPOSITORY else ""
# Local files that stay out of Git (.gitignore).
LOCAL_ONLY = (".claude", "CLAUDE.md", ".copier-answers.yml", ".worktreeinclude")
TRANSLATIONS = COMPONENT / "translations"
PLACEHOLDER = re.compile(r"\{(\w+)\}")
# Folders that are no part of the repository's content.
SKIPPED = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".promo",
}
# Worktrees of other branches, kept inside the repository.
SKIPPED_PATHS = {ROOT / ".claude" / "worktrees"}
TEXT_SUFFIXES = {
    ".cfg",
    ".ini",
    ".js",
    ".json",
    ".md",
    ".mjs",
    ".ps1",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}


def read_json(path: Path) -> Any:
    """A JSON file of the repository."""
    return json.loads(path.read_text("utf-8"))


def repository_files() -> Iterator[Path]:
    """Every file of the repository, without tool folders."""
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIPPED and Path(folder, d) not in SKIPPED_PATHS]
        for name in files:
            yield Path(folder) / name


# --- manifest.json and hacs.json -------------------------------------------------------------


def test_manifest() -> None:
    """The keys hassfest wants, in its order, and the links of this repository."""
    manifest = read_json(COMPONENT / "manifest.json")
    keys = list(manifest)
    assert keys[:2] == ["domain", "name"], "hassfest wants domain and name first"
    assert keys[2:] == sorted(keys[2:]), "hassfest wants the other keys sorted"
    for key in (
        "codeowners",
        "config_flow",
        "documentation",
        "integration_type",
        "iot_class",
        "issue_tracker",
        "requirements",
        "version",
    ):
        assert key in manifest, key
    assert [path.name for path in COMPONENTS] == [DOMAIN], "HACS manages one integration"
    assert manifest["domain"] == DOMAIN
    assert REPOSITORY, "documentation: the repository on GitHub"
    assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"]), "a release needs X.Y.Z"
    assert manifest["documentation"].startswith(REPOSITORY)
    assert manifest["issue_tracker"] == f"{REPOSITORY}/issues"


def test_hacs_json() -> None:
    """The Marketplace shows the same name, and every README names the same minimum."""
    hacs = read_json(ROOT / "hacs.json")
    assert hacs["name"] == read_json(COMPONENT / "manifest.json")["name"]
    minimum = re.fullmatch(r"(\d{4}\.\d{1,2})\.\d+", hacs["homeassistant"])
    assert minimum, "hacs.json: homeassistant as 2026.11.0"
    for readme in ROOT.glob("README*.md"):
        assert f"Home Assistant {minimum.group(1)}" in readme.read_text("utf-8"), readme.name


def test_zip_release() -> None:
    """The Marketplace looks for the zip that .github/workflows/release.yml attaches."""
    hacs = read_json(ROOT / "hacs.json")
    if not hacs.get("zip_release"):
        pytest.skip("the Marketplace installs from the source of the tag")
    assert hacs.get("filename") == f"{DOMAIN}.zip", "the name release.yml gives the zip"
    # The Marketplace asks for the zip on the default branch too, where there is none.
    assert hacs.get("hide_default_branch") is True, "installing from the default branch fails"


def test_constraints_match_home_assistant() -> None:
    """requirements-test.txt pins HA's libraries to the release the tests run on."""
    text = (ROOT / "requirements-test.txt").read_text("utf-8")
    releases = re.findall(
        r"^-c https://raw\.githubusercontent\.com/home-assistant/core/([^/]+)/"
        r"homeassistant/package_constraints\.txt$",
        text,
        re.MULTILINE,
    )
    assert releases == [HA_VERSION], (
        f"constraints of {releases}, installed Home Assistant {HA_VERSION}: "
        "pip install -r requirements-test.txt, or fix the address"
    )


# --- diagnostics and brand icons -------------------------------------------------------------

# The icons of the skeleton carry this text in a PNG text chunk (scripts/make_placeholder_icons.py
# of the template).
PLACEHOLDER_MARK = b"ha-integration-template placeholder"


def test_diagnostics_platform() -> None:
    """The bug form asks for the diagnostics file, so the integration offers one."""
    diagnostics = COMPONENT / "diagnostics.py"
    assert diagnostics.exists(), "diagnostics.py: the bug form asks for the file"
    code = diagnostics.read_text("utf-8")
    assert "async def async_get_config_entry_diagnostics(" in code
    # Home Assistant sets runtime_data only once the setup succeeded. Read directly, it fails the
    # download (HTTP 500) for exactly the entries the file should explain.
    assert "entry.runtime_data" not in code, (
        "diagnostics.py reads entry.runtime_data directly: use getattr(entry, 'runtime_data', None)"
    )


@pytest.mark.parametrize(("name", "size"), [("icon.png", 256), ("icon@2x.png", 512)])
def test_brand_icon(name: str, size: int) -> None:
    """Home Assistant shows the icon of a custom integration from brand/, as square PNGs."""
    icon = COMPONENT / "brand" / name
    assert icon.exists(), f"brand/{name}: without it Home Assistant shows no icon"
    data = icon.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "not a PNG"
    assert struct.unpack(">II", data[16:24]) == (size, size), f"{size} × {size} px"
    if PLACEHOLDER_MARK in data:
        pytest.skip("placeholder of the template: an own motif before the first release")


# --- translations ----------------------------------------------------------------------------


def flatten(tree: Any, prefix: str = "") -> dict[str, str]:
    """Texts of a nested dictionary by their dotted keys."""
    if isinstance(tree, dict):
        flat: dict[str, str] = {}
        for key, value in tree.items():
            flat.update(flatten(value, f"{prefix}{key}."))
        return flat
    return {prefix.rstrip("."): str(tree)}


def translation(language: str) -> dict[str, str]:
    """A translation file of the integration, flattened."""
    return flatten(read_json(TRANSLATIONS / f"{language}.json"))


LANGUAGES = sorted(p.stem for p in TRANSLATIONS.glob("*.json") if p.stem != "en")


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_complete(language: str) -> None:
    """The same texts as English, each with the placeholders of the English one."""
    english, other = translation("en"), translation(language)
    assert sorted(set(english) - set(other)) == [], "missing"
    assert sorted(set(other) - set(english)) == [], "not in en.json"
    for key, text in english.items():
        assert set(PLACEHOLDER.findall(other[key])) == set(PLACEHOLDER.findall(text)), key
        assert bool(other[key].strip()) == bool(text.strip()), key


def test_latin_american_spanish_is_spanish() -> None:
    """Home Assistant loads es-419.json for Latin American Spanish, not es.json."""
    if not (TRANSLATIONS / "es.json").exists():
        pytest.skip("no Spanish")
    spanish = (TRANSLATIONS / "es.json").read_text("utf-8")
    assert (TRANSLATIONS / "es-419.json").read_text("utf-8") == spanish


def test_services_are_translated() -> None:
    """Every action of services.yaml has a name and a description in en.json."""
    services_file = COMPONENT / "services.yaml"
    if not services_file.exists():
        pytest.skip("no actions")
    services = yaml.safe_load(services_file.read_text("utf-8")) or {}
    english = translation("en")
    for service, spec in services.items():
        assert f"services.{service}.name" in english, service
        assert f"services.{service}.description" in english, service
        for field in (spec or {}).get("fields", {}):
            assert f"services.{service}.fields.{field}.name" in english, f"{service}.{field}"


# --- README in several languages -------------------------------------------------------------
# README.md is the English page and the one the Marketplace shows; the others translate it. These
# checks keep them the same page: a change made to one and forgotten in another fails here.

FENCE = re.compile(r"^```([^\n]*)\n(.*?)^```$", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\]\(([^)\s]+)\)")
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
# The text of a comment in a code block, which the translations translate.
CODE_COMMENT = re.compile(r"(^|\s)(#|//).*$")
# The languages a README can have, in the order of the language switch, with their own names.
README_LANGUAGES = {
    "README.md": "English",
    "README.de.md": "Deutsch",
    "README.fr.md": "Français",
    "README.es.md": "Español",
    "README.it.md": "Italiano",
}
READMES = [ROOT / name for name in README_LANGUAGES if (ROOT / name).exists()]
TRANSLATED_READMES = [p for p in READMES if p.name != "README.md"]
BLOB = f"{REPOSITORY}/blob/main/"
RAW = REPOSITORY.replace("https://github.com/", "https://raw.githubusercontent.com/") + "/main/"


def switch(readme: Path) -> str:
    """The language switch under the title: the page's own language in bold, links to the others."""
    return " · ".join(
        f"**{README_LANGUAGES[other.name]}**"
        if other == readme
        else f"[{README_LANGUAGES[other.name]}]({BLOB}{other.name})"
        for other in READMES
    )


def prose(text: str) -> str:
    """A page without its code blocks."""
    return FENCE.sub("", text)


def headings(text: str) -> list[tuple[int, str]]:
    """Level and text of each heading."""
    return [
        (len(match[1]), match[2].strip())
        for match in re.finditer(r"^(#{1,6}) (.+)$", prose(text), re.MULTILINE)
    ]


def anchors(text: str) -> set[str]:
    """GitHub's anchors of the headings: lower case, no punctuation, - for spaces, -1 on repeats."""
    seen: Counter[str] = Counter()
    found = set()
    for _, heading in headings(text):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        found.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
        seen[slug] += 1
    return found


def tables(text: str) -> list[tuple[int, int]]:
    """Rows and columns of each table."""
    shapes = []
    rows: list[str] = []
    for line in [*text.splitlines(), ""]:
        if line.lstrip().startswith("|"):
            rows.append(line)
        elif rows:
            shapes.append((len(rows), len(re.findall(r"(?<!\\)\|", rows[0])) - 1))
            rows = []
    return shapes


def page(readme: Path) -> dict[str, Any]:
    """What must be the same in every language."""
    text = readme.read_text("utf-8")
    body = prose(text.replace(switch(readme), "") if len(READMES) > 1 else text)
    links = LINK.findall(body)
    return {
        "heading levels": [level for level, _ in headings(text)],
        "pictures": IMAGE.findall(body),
        "links": Counter(target for target in links if not target.startswith("#")),
        "links within the page": len([target for target in links if target.startswith("#")]),
        "comments": re.findall(r"<!--.*?-->", body),
        "callouts": re.findall(r"^> \[!\w+\]$", body, re.MULTILINE),
        "tables": tables(body),
        "code": [
            (info, [CODE_COMMENT.sub("", line).rstrip() for line in code.splitlines()])
            for info, code in FENCE.findall(text)
        ],
    }


def test_readme_languages_known() -> None:
    """Every README is one the checks know: README.md and the languages of the template."""
    assert sorted(p.name for p in ROOT.glob("README*.md")) == sorted(p.name for p in READMES)


@pytest.mark.parametrize("readme", TRANSLATED_READMES, ids=lambda p: p.name)
def test_readme_same_page(readme: Path) -> None:
    """A translation has what README.md has, in the same places; comments in code may differ."""
    english, other = page(ROOT / "README.md"), page(readme)
    for part, value in english.items():
        assert other[part] == value, part


@pytest.mark.skipif(len(READMES) < 2, reason="the README has one language")
@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_readme_language_switch(readme: Path) -> None:
    """Under the title, each README leads to the others, as absolute GitHub links (the Marketplace
    shows README.md on its own, so relative links would lead nowhere there)."""
    lines = readme.read_text("utf-8").splitlines()
    assert lines[0].startswith("# ")
    assert lines[1:4] == ["", switch(readme), ""]


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_readme_anchors(readme: Path) -> None:
    """Every in-page link of a README leads to a heading of it."""
    text = readme.read_text("utf-8")
    found = anchors(text)
    for target in LINK.findall(prose(text)):
        if target.startswith("#"):
            assert unquote(target[1:]) in found, target


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_readme_links_to_files(readme: Path) -> None:
    """A link or picture of this repository leads to a file that is there."""
    for target in LINK.findall(prose(readme.read_text("utf-8"))):
        for prefix in (BLOB, RAW):
            if target.startswith(prefix):
                target = target.removeprefix(prefix)
                break
        else:
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
        assert (ROOT / unquote(target.split("#")[0])).exists(), target


# --- issue forms -----------------------------------------------------------------------------
# GitHub checks a form only when someone opens an issue, and then shows a broken one as no form.

FORMS = sorted((ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"))
FIELDS = {"markdown", "textarea", "input", "dropdown", "checkboxes"}


@pytest.mark.parametrize("form", [p for p in FORMS if p.name != "config.yml"], ids=lambda p: p.name)
def test_issue_form(form: Path) -> None:
    """An issue form has a name, a description and fields with their own ids and labels."""
    data = yaml.safe_load(form.read_text("utf-8"))
    assert data["name"] and data["description"]
    ids, labels = [], []
    for field in data["body"]:
        assert field["type"] in FIELDS, field
        if field["type"] == "markdown":
            assert field["attributes"]["value"]
            continue
        ids.append(field["id"])
        labels.append(field["attributes"]["label"])
        if field["type"] == "dropdown":
            assert field["attributes"]["options"], field["id"]
    assert len(ids) == len(set(ids)), ids
    assert len(labels) == len(set(labels)), labels


def test_issue_config() -> None:
    """Blank issues are off, so every report comes through a form."""
    config = yaml.safe_load((ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml").read_text("utf-8"))
    assert config["blank_issues_enabled"] is False
    for link in config.get("contact_links", []):
        assert link["name"] and link["url"].startswith("https://") and link["about"]


# --- files that stay local -------------------------------------------------------------------


def test_local_files_not_in_git() -> None:
    """The local files are not committed: .gitignore keeps them out."""
    if not (ROOT / ".git").exists() or shutil.which("git") is None:
        pytest.skip("not a Git checkout")
    tracked = subprocess.run(
        ["git", "ls-files", "--", *LOCAL_ONLY],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout.split()
    assert tracked == [], "local only; git rm --cached them"


# --- leftovers of a template update ----------------------------------------------------------

CONFLICT = ("<" * 7 + " ", ">" * 7 + " ")


def test_no_update_leftovers() -> None:
    """No .rej files and no conflict markers from `copier update` get committed."""
    rejected = [p.relative_to(ROOT) for p in repository_files() if p.suffix == ".rej"]
    assert rejected == []
    for path in repository_files():
        if path.suffix not in TEXT_SUFFIXES:
            continue
        for number, line in enumerate(path.read_text("utf-8", errors="replace").splitlines(), 1):
            assert not line.startswith(CONFLICT), f"{path.relative_to(ROOT)}:{number}"
