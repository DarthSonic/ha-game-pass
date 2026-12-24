"""The bundled hls.js and the strategy: the card asks for the files the integration serves."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.xbox_game_pass.const import STRATEGY_FILE, STRATEGY_URL

from .common import FakeCatalog
from .test_init import setup

FRONTEND = Path(__file__).parent.parent / "custom_components" / "xbox_game_pass" / "frontend"


def test_card_loads_the_bundled_hls_js() -> None:
    """HLS_URL points at vendor/hls.min.js under the served path, with its version."""
    script = (FRONTEND / STRATEGY_FILE).read_text(encoding="utf-8")
    match = re.search(r'const HLS_URL = "([^"]+)";', script)
    assert match is not None
    path, _, query = match.group(1).partition("?")
    assert path == f"{STRATEGY_URL}/vendor/hls.min.js"

    notes = (FRONTEND / "vendor" / "README.md").read_text(encoding="utf-8")
    version = re.search(r"## hls\.js (\S+)", notes)
    assert version is not None
    assert query == f"v={version.group(1)}"

    bundled = (FRONTEND / "vendor" / "hls.min.js").read_bytes()
    assert hashlib.sha256(bundled).hexdigest() in notes
    assert (FRONTEND / "vendor" / "LICENSE.hls.js").is_file()


async def test_only_the_dashboard_files_are_served(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_client_no_auth: ClientSessionGenerator,
) -> None:
    """The browser gets the strategy and hls.js without a login, and nothing else."""
    assert await async_setup_component(hass, "http", {})
    # The frontend is not installed in the tests; the integration only looks for it.
    hass.config.components.add("frontend")
    with patch("custom_components.xbox_game_pass.add_extra_js_url") as add_module:
        await setup(hass, entry)
    module = add_module.call_args_list[0].args[1]
    script = (FRONTEND / STRATEGY_FILE).read_text(encoding="utf-8")
    match = re.search(r'const HLS_URL = "([^"]+)";', script)
    assert match is not None

    client = await hass_client_no_auth()
    for url, file in (
        (module, FRONTEND / STRATEGY_FILE),
        (match.group(1), FRONTEND / "vendor" / "hls.min.js"),
    ):
        response = await client.get(url)
        assert response.status == 200, url
        # A module has to come as JavaScript, or the browser refuses it.
        assert "javascript" in response.headers["Content-Type"], url
        assert await response.read() == file.read_bytes(), url
    for other in ("vendor/README.md", "vendor/LICENSE.hls.js", "vendor/", ""):
        response = await client.get(f"{STRATEGY_URL}/{other}")
        assert response.status == 404, other
