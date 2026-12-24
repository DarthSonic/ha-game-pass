"""The footer of the dashboard with the links to support the project; its x hides it for 30 days.

From the template ha-integration-template, like the footer: change it there, not in a project.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from homeassistant.components.frontend.storage import async_setup_frontend_storage
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.xbox_game_pass.const import DOMAIN

FOLDER = Path(__file__).parent.parent / "custom_components" / DOMAIN / "frontend"
FILE = FOLDER / "support-footer.js"
RUNNER = Path(__file__).parent / "frontend" / "support_footer.mjs"
NODE = shutil.which("node")
TYPE = f"{DOMAIN.replace('_', '-')}-support"
KEY = f"{DOMAIN}_support"
LINKS = [
    "https://github.com/sponsors/DarthSonic",
    "https://ko-fi.com/darthsonic",
]


@pytest.fixture(name="footer", scope="module")
def footer_fixture() -> dict[str, Any]:
    """What the footer did in each case of the runner."""
    if NODE is None:
        pytest.skip("Node.js is needed for the dashboard")
    result = subprocess.run(
        [NODE, str(RUNNER), str(FILE), TYPE],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_links(footer: dict[str, Any]) -> None:
    """The links of this project and the x, in every language; nothing from other sites."""
    pages = footer["html"]
    for html in pages.values():
        assert [part.split('"')[0] for part in html.split('href="')[1:]] == LINKS
        assert html.count('target="_blank" rel="noreferrer noopener"') == len(LINKS)
        assert "undefined" not in html
        assert "<img" not in html
    for language, text in {
        "en": "Hide for 30 days",
        "de": "Für 30 Tage ausblenden",
        "fr": "Masquer pendant 30 jours",
        "es": "Ocultar durante 30 días",
        "it": "Nascondi per 30 giorni",
    }.items():
        button = f'<button class="close" type="button" title="{text}" aria-label="{text}">'
        assert button in pages[language]
    assert pages["pt-BR"] == pages["en"]
    assert pages["de-AT"] == pages["de"]


def test_away_for_30_days(footer: dict[str, Any]) -> None:
    """It is away for 30 days after it was closed, then it is back."""
    assert footer["never"]
    assert footer["missing"]
    assert not footer["closed_now"]
    assert not footer["after_29_days"]
    assert footer["after_31_days"]
    # A device whose clock is behind the one it was closed on; one with a wrong date.
    assert not footer["clock_a_little_ahead"]
    assert footer["clock_far_ahead"]


def test_odd_answers(footer: dict[str, Any]) -> None:
    """Whatever is kept there, the footer shows rather than failing."""
    assert footer["garbage"] == [True] * 6
    assert footer["no_answer"]


def test_no_flash(footer: dict[str, Any]) -> None:
    """Until Home Assistant has answered it is away, so a closed footer does not flash up."""
    assert not footer["before_answer"]
    assert footer["after_answer"]


def test_close(footer: dict[str, Any]) -> None:
    """The x hides the footer of every view; Home Assistant keeps the time with the user."""
    assert not footer["clicked"]
    assert footer["click_events"] == ["card-visibility-changed"]
    assert footer["other_views"] == [False, False]
    assert footer["sent"] == [
        {"type": "frontend/get_user_data", "key": KEY},
        {
            "type": "frontend/set_user_data",
            "key": KEY,
            "value": {"closed": "2026-12-24T12:00:00.000Z"},
        },
    ]
    assert not footer["clicked_not_kept"]


def test_editor(footer: dict[str, Any]) -> None:
    """While the dashboard is edited it can be seen, so it can be changed or removed."""
    assert footer["editor"]
    assert footer["editor_clicked"]
    assert footer["editor_sent"] == ["frontend/get_user_data"]
    assert not footer["editor_left"]


async def test_home_assistant_keeps_it(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    footer: dict[str, Any],
) -> None:
    """The real commands take what the footer sends, also from a user without admin rights."""
    await async_setup_frontend_storage(hass)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    read, write = footer["sent"]
    values = []
    for message in (read, write, read):
        await client.send_json_auto_id(message)
        answer = await client.receive_json()
        assert answer["success"]
        values.append(answer["result"])
    assert values == [{"value": None}, None, {"value": write["value"]}]


async def test_dashboard_loads_it(
    hass: HomeAssistant, hass_client_no_auth: ClientSessionGenerator
) -> None:
    """A project with a dashboard uses the footer, serves its file and has the browser load it."""
    others = [file for file in FOLDER.glob("*.js") if file != FILE]
    if not others:
        pytest.skip("The integration brings no dashboard yet")
    assert any(TYPE in file.read_text("utf-8") for file in others)

    assert await async_setup_component(hass, "http", {})
    # The frontend is not installed in the tests; the integration only looks for it.
    hass.config.components.add("frontend")
    hass.data["frontend_extra_module_url"] = urls = set()
    assert await async_setup_component(hass, DOMAIN, {})
    ours = [str(url) for url in urls if f"/{FILE.name}?" in str(url)]
    assert len(ours) == 1
    # The hash of this very file, so that browsers load a changed footer at once.
    assert ours[0].endswith(hashlib.sha256(FILE.read_bytes()).hexdigest()[:10])
    response = await (await hass_client_no_auth()).get(ours[0])
    assert response.status == 200
    assert "javascript" in response.headers["Content-Type"]
    assert await response.read() == FILE.read_bytes()
