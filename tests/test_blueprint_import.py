"""Importing the blueprints as users do: from the addresses in the README.

Home Assistant saves a blueprint imported from GitHub under "<owner>/<file name>", so ours
land in "DarthSonic/". A re-import (Blueprints, ⋮, Re-import blueprint) fetches the file
from the blueprint's source_url again and writes it over the path the blueprint already
has, wherever that is. Importing the same address again offers to replace the file of
the first import. These tests keep the addresses such that both stay true.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import yaml as yaml_util
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

ROOT = Path(__file__).parent.parent
PUBLISHED = sorted((ROOT / "blueprints" / "automation").rglob("*.yaml"))
REPOSITORY = "https://github.com/DarthSonic/ha-game-pass/blob/main/"
RAW = "https://raw.githubusercontent.com/DarthSonic/ha-game-pass/main/"
IMPORT_ADDRESS = re.compile(
    r"https://github\.com/DarthSonic/ha-game-pass/blob/main/blueprints/[^\s)\"'<>]+?\.yaml"
)


@pytest.fixture
def hass_config_dir(hass_tmp_config_dir: str) -> str:
    """A configuration folder of its own, without the blueprints other tests leave there.

    A configuration.yaml lets Home Assistant reload the automations after a blueprint
    is replaced, as it does in a real installation.
    """
    folder = Path(hass_tmp_config_dir)
    shutil.rmtree(folder / "blueprints", ignore_errors=True)
    (folder / "configuration.yaml").write_text("{}\n", "utf-8")
    return hass_tmp_config_dir


def source_url(blueprint: Path) -> str:
    """The address a re-import fetches the blueprint from."""
    return yaml_util.load_yaml_dict(blueprint)["blueprint"]["source_url"]


def automation_blueprints(hass: HomeAssistant) -> set[str]:
    """The paths of all automation blueprints in the configuration."""
    folder = Path(hass.config.path("blueprints", "automation"))
    return {path.relative_to(folder).as_posix() for path in folder.rglob("*.yaml")}


def test_blueprints_point_to_themselves() -> None:
    """A re-import fetches the same file, from main."""
    assert PUBLISHED
    for blueprint in PUBLISHED:
        assert source_url(blueprint) == REPOSITORY + blueprint.relative_to(ROOT).as_posix()


@pytest.mark.parametrize(
    "readme_file", ["README.md", "README.de.md", "README.fr.md", "README.es.md", "README.it.md"]
)
def test_readme_imports_the_published_blueprints(readme_file: str) -> None:
    """Each import address in a README is a published blueprint, and each one is there."""
    readme = unquote((ROOT / readme_file).read_text("utf-8"))
    assert set(IMPORT_ADDRESS.findall(readme)) == {source_url(path) for path in PUBLISHED}


@pytest.mark.parametrize("blueprint", PUBLISHED, ids=lambda path: path.stem)
async def test_import_again_replaces_the_same_file(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    aioclient_mock: AiohttpClientMocker,
    blueprint: Path,
) -> None:
    """Imported twice from the README, a blueprint stays one file, at the first path."""
    url = source_url(blueprint)
    aioclient_mock.get(
        RAW + blueprint.relative_to(ROOT).as_posix(), text=blueprint.read_text("utf-8")
    )
    assert await async_setup_component(hass, "automation", {})
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    before = automation_blueprints(hass)

    async def import_blueprint() -> dict[str, Any]:
        """What the import dialog does: fetch, then save under the path it suggests."""
        await client.send_json_auto_id({"type": "blueprint/import", "url": url})
        imported = await client.receive_json()
        assert imported["success"], imported
        result = imported["result"]
        await client.send_json_auto_id(
            {
                "type": "blueprint/save",
                "domain": "automation",
                "path": result["suggested_filename"],
                "yaml": result["raw_data"],
                "source_url": url,
                "allow_override": result["exists"],
            }
        )
        saved = await client.receive_json()
        assert saved["success"], saved
        return result

    first = await import_blueprint()
    assert first["suggested_filename"] == f"DarthSonic/{blueprint.stem}"
    assert not first["exists"]
    assert automation_blueprints(hass) == before | {f"DarthSonic/{blueprint.name}"}

    second = await import_blueprint()
    assert second["suggested_filename"] == first["suggested_filename"]
    assert second["exists"]
    assert automation_blueprints(hass) == before | {f"DarthSonic/{blueprint.name}"}
