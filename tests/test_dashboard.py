"""The dashboard in the sidebar: there after the setup, gone with the entry, never a second one."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.components.frontend import DATA_PANELS, async_panel_exists
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components import xbox_game_pass
from custom_components.xbox_game_pass.const import (
    CONF_DASHBOARD,
    CONF_LANGUAGE,
    CONF_MARKET,
    DASHBOARD_ICON,
    DASHBOARD_PATH,
    DASHBOARD_TITLE,
    DOMAIN,
    STRATEGY_FILE,
    STRATEGY_TYPE,
)
from custom_components.xbox_game_pass.dashboard import GamePassDashboard, is_game_pass_dashboard

from .common import FakeCatalog, make_entry
from .test_frontend import NODE, generate
from .test_init import setup

STRATEGY = {"strategy": {"type": STRATEGY_TYPE}}
GAMES = {"type": "custom:xbox-game-pass-games", "entity": "sensor.new_games"}
FOOTER = {"type": "custom:xbox-game-pass-support"}


def view(*cards: dict[str, Any]) -> dict[str, Any]:
    """A sections view with these cards, as the strategy makes them."""
    return {"type": "sections", "sections": [{"type": "grid", "cards": list(cards)}]}


# What "Take control" leaves of the dashboard: its views, without the strategy.
TAKEN_OVER = {"title": "Xbox Game Pass", "views": [view(GAMES, FOOTER), view(GAMES, FOOTER)]}


@pytest.fixture(autouse=True)
async def lovelace(hass: HomeAssistant) -> None:
    """Home Assistant's dashboards."""
    assert await async_setup_component(hass, "lovelace", {})


async def ask(client: Any, command: str, **data: Any) -> dict[str, Any]:
    """Send a command; returns the whole answer."""
    await client.send_json_auto_id({"type": command, **data})
    return await client.receive_json()


async def add_own(
    client: Any, url_path: str, config: dict[str, Any] | None, title: str = "Mine"
) -> None:
    """Add a dashboard like the dialog does; without a config it stays empty."""
    made = await ask(
        client, "lovelace/dashboards/create", url_path=url_path, title=title, mode="storage"
    )
    assert made["success"]
    if config is not None:
        saved = await ask(client, "lovelace/config/save", url_path=url_path, config=config)
        assert saved["success"]


async def test_there_after_the_setup(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """In the sidebar, in the list of dashboards, and with the strategy as its content.

    The entry has no option for it, like every entry from before.
    """
    assert CONF_DASHBOARD not in entry.options
    client = await hass_ws_client(hass)
    assert not async_panel_exists(hass, DASHBOARD_PATH)
    await setup(hass, entry)
    panel = hass.data[DATA_PANELS][DASHBOARD_PATH]
    assert panel.component_name == "lovelace"
    assert panel.sidebar_title == "Xbox Game Pass"
    assert panel.require_admin is False
    listed = (await ask(client, "lovelace/dashboards/list"))["result"]
    assert [d["mode"] for d in listed if d["url_path"] == DASHBOARD_PATH] == ["yaml"]
    config = await ask(client, "lovelace/config", url_path=DASHBOARD_PATH)
    assert config["result"] == STRATEGY
    refused = await ask(client, "lovelace/config/save", url_path=DASHBOARD_PATH, config={})
    assert refused["success"] is False

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert async_panel_exists(hass, DASHBOARD_PATH)
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not async_panel_exists(hass, DASHBOARD_PATH)
    listed = (await ask(client, "lovelace/dashboards/list"))["result"]
    assert not [d for d in listed if d["url_path"] == DASHBOARD_PATH]


async def test_switched_off(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """The option hides it and brings it back."""
    entry = make_entry(**{CONF_DASHBOARD: False})
    await setup(hass, entry)
    assert not async_panel_exists(hass, DASHBOARD_PATH)
    for shown in (True, False):
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_DASHBOARD: shown}
        )
        assert await hass.config_entries.async_reload(entry.entry_id)
        assert async_panel_exists(hass, DASHBOARD_PATH) is shown


@pytest.mark.parametrize("url_path", ["game-pass", DASHBOARD_PATH])
@pytest.mark.parametrize(
    "own", [STRATEGY, {"strategy": {"type": STRATEGY_TYPE, "layout": "grid"}}, TAKEN_OVER]
)
async def test_own_dashboard_stays_the_only_one(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    url_path: str,
    own: dict[str, Any],
) -> None:
    """Whoever added a Game Pass dashboard, at any address, gets no second one."""
    client = await hass_ws_client(hass)
    await add_own(client, url_path, own, "Game Pass")
    before = (await ask(client, "lovelace/dashboards/list"))["result"]
    await setup(hass, entry)
    assert (await ask(client, "lovelace/dashboards/list"))["result"] == before
    assert (await ask(client, "lovelace/config", url_path=url_path))["result"] == own
    assert hass.data[DATA_PANELS][url_path].sidebar_title == "Game Pass"

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert (await ask(client, "lovelace/dashboards/list"))["result"] == before
    assert hass.data[DATA_PANELS][url_path].sidebar_title == "Game Pass"


async def test_own_dashboard_read_from_disk(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """After a restart nobody has opened the dashboard yet: its file is read."""
    await add_own(await hass_ws_client(hass), "game-pass", STRATEGY)
    # As after a start: known, but not loaded.
    stored = hass.data[LOVELACE_DATA].dashboards["game-pass"]
    stored._data = stored._json_config = None
    await setup(hass, entry)
    assert not async_panel_exists(hass, DASHBOARD_PATH)


async def test_other_dashboards_do_not_matter(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """An empty one, a broken one, one of something else, and one with a list of games."""
    client = await hass_ws_client(hass)
    await add_own(client, "still-empty", None)
    await add_own(client, "the-broken", {"views": []})
    await add_own(client, "the-map", {"strategy": {"type": "map"}})
    await add_own(client, "my-home", {"views": [view(GAMES), view({"type": "clock"})]})
    with patch.object(
        hass.data[LOVELACE_DATA].dashboards["the-broken"],
        "async_load",
        side_effect=HomeAssistantError("broken"),
    ) as load:
        await setup(hass, entry)
    load.assert_awaited_once()
    assert async_panel_exists(hass, DASHBOARD_PATH)


async def test_unrelated_dashboard_at_the_address(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """Whatever is at the address stays there, also without a configuration."""
    await add_own(await hass_ws_client(hass), DASHBOARD_PATH, None)
    await setup(hass, entry)
    assert hass.data[DATA_PANELS][DASHBOARD_PATH].sidebar_title == "Mine"
    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.data[DATA_PANELS][DASHBOARD_PATH].sidebar_title == "Mine"


async def test_several_entries_share_it(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """One dashboard for all regions; it goes with the last entry that wants it."""
    second = MockConfigEntry(
        domain=DOMAIN,
        title="Xbox Game Pass US",
        unique_id="us_en-us",
        data={CONF_MARKET: "US", CONF_LANGUAGE: "en-US"},
        options=dict(entry.options),
    )
    entry.add_to_hass(hass)
    second.add_to_hass(hass)
    # Sets up all entries of the integration at once, as at a start.
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    assert entry.state is second.state is ConfigEntryState.LOADED
    dashboard = hass.data[LOVELACE_DATA].dashboards[DASHBOARD_PATH]
    assert isinstance(dashboard, GamePassDashboard)
    assert dashboard.entries == {entry.entry_id, second.entry_id}

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert async_panel_exists(hass, DASHBOARD_PATH)
    assert dashboard.entries == {second.entry_id}
    assert await hass.config_entries.async_remove(second.entry_id)
    await hass.async_block_till_done()
    assert not async_panel_exists(hass, DASHBOARD_PATH)
    assert DASHBOARD_PATH not in hass.data[LOVELACE_DATA].dashboards


async def test_without_the_inner_parts(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Should Home Assistant move them, the integration works without the sidebar entry."""
    monkeypatch.setattr(xbox_game_pass, "async_show_dashboard", None)
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.data.views
    assert "add it under Dashboards" in caplog.text


async def test_changed_inner_parts(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Should Home Assistant ask more of a dashboard, only the sidebar entry is missing."""
    with patch.object(GamePassDashboard, "__abstractmethods__", frozenset({"async_new"})):
        await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert not async_panel_exists(hass, DASHBOARD_PATH)
    assert "add it under Dashboards" in caplog.text


async def test_without_dashboards(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A Home Assistant without a frontend has no sidebar; that is no reason for a warning."""
    del hass.data[LOVELACE_DATA]
    await setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    assert "add it under Dashboards" not in caplog.text


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        (STRATEGY, True),
        (TAKEN_OVER, True),
        ({"views": [view(GAMES, GAMES)]}, False),
        ({"views": [view({"type": "vertical-stack", "cards": [GAMES]}), view(GAMES)]}, True),
        ({"strategy": {"type": "custom:playstation-plus"}}, False),
        ({"strategy": "custom:xbox-game-pass"}, False),
        ({"views": None}, False),
        ({}, False),
        ("text", False),
        (None, False),
    ],
)
def test_what_counts_as_a_game_pass_dashboard(config: Any, expected: bool) -> None:
    """The strategy, or cards of the integration in more than one view."""
    assert is_game_pass_dashboard(config) is expected


@pytest.mark.skipif(NODE is None, reason="Node.js is needed for the strategy")
@pytest.mark.parametrize("config", [{}, {"sponsor": False, "search": False, "layout": "grid"}])
async def test_taken_over_dashboard_is_recognized(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    tmp_path: Path,
    config: dict[str, Any],
) -> None:
    """What the strategy really makes counts, also with as little in it as its options allow."""
    await setup(hass, entry)
    made = await hass.async_add_executor_job(lambda: generate(hass, tmp_path, config=config))
    assert "strategy" not in made["dashboard"]
    assert is_game_pass_dashboard(made["dashboard"])


def test_same_as_the_dialog() -> None:
    """Strategy, title, icon and address are those of the strategy file."""
    component = Path(xbox_game_pass.__file__).parent
    code = (component / "frontend" / STRATEGY_FILE).read_text("utf-8")
    assert f'"ll-strategy-dashboard-{STRATEGY_TYPE.removeprefix("custom:")}"' in code
    assert f'title: texts(hass).title, icon: "{DASHBOARD_ICON}"' in code
    titles = re.findall(r'^    title: (".*"),$', code, re.MULTILINE)
    assert len(titles) == 5
    assert {json.loads(title) for title in titles} == {DASHBOARD_TITLE}
    assert DASHBOARD_TITLE.lower().replace(" ", "-") == DASHBOARD_PATH
