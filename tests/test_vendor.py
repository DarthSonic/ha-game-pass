"""The bundled hls.js: the card asks for the file the integration serves."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from custom_components.xbox_game_pass.const import STRATEGY_FILE, STRATEGY_URL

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
