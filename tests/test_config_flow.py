"""Config and options flow."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.xbox_game_pass.api import GamePassClient, GamePassError
from custom_components.xbox_game_pass.const import DOMAIN

from .common import FakeCatalog, make_entry


async def test_user_flow_defaults_to_home_assistant_settings(
    hass: HomeAssistant, catalog: FakeCatalog
) -> None:
    """Market and language come from the Home Assistant settings."""
    hass.config.country = "AT"
    hass.config.language = "de"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    schema = result["data_schema"].schema
    defaults = {str(key): key.default() for key in schema}
    assert defaults == {"market": "AT", "language": "de-AT", "tier": "ultimate"}

    with patch("custom_components.xbox_game_pass.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"market": "at", "language": "de", "tier": "ultimate"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Xbox Game Pass AT"
    assert result["data"] == {"market": "AT", "language": "de-AT"}
    assert result["options"]["window_weeks"] == 4
    assert result["options"]["tier"] == "ultimate"
    # A new entry gets all platforms of its plan.
    assert result["options"]["platforms"] == ["console", "pc", "ea_play", "ubisoft"]
    assert result["options"]["dashboard"] is True
    assert result["result"].unique_id == "at_de-at"


async def test_user_flow_with_a_smaller_plan(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """The plan chosen at setup brings its own platforms."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch("custom_components.xbox_game_pass.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"market": "DE", "language": "de-DE", "tier": "pc_game_pass"}
        )
    assert result["options"]["tier"] == "pc_game_pass"
    assert result["options"]["platforms"] == ["pc", "ea_play"]


async def test_user_flow_errors(hass: HomeAssistant) -> None:
    """Network problems and markets without a catalog are reported."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch.object(GamePassClient, "async_get_list", side_effect=GamePassError("down")):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"market": "DE", "language": "de-DE"}
        )
    assert result["errors"] == {"base": "cannot_connect"}

    with patch.object(GamePassClient, "async_get_list", return_value=[]):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"market": "XX", "language": "en"}
        )
    assert result["errors"] == {"market": "no_catalog"}


async def test_user_flow_aborts_when_configured(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """The same market and language only once."""
    make_entry().add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"market": "DE", "language": "de-DE"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Options are stored as whole numbers; at least one platform is needed."""
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    # An entry from before 0.3 has no plan stored: it is Ultimate.
    defaults = {str(key): key.default() for key in result["data_schema"].schema}
    assert defaults == {"tier": "ultimate"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"tier": "ultimate"}
    )
    assert result["step_id"] == "settings"
    values = {
        "platforms": [],
        "window_weeks": 6.0,
        "include_dlc": True,
        "scan_interval": 3.0,
        "catalog_details": False,
        "llm_tools": False,
        "dashboard": False,
    }
    result = await hass.config_entries.options.async_configure(result["flow_id"], values)
    assert result["errors"] == {"platforms": "no_platform"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**values, "platforms": ["ubisoft", "pc", "console"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        "tier": "ultimate",
        "platforms": ["console", "pc", "ubisoft"],
        "window_weeks": 6,
        "include_dlc": True,
        "scan_interval": 3,
        "catalog_details": False,
        "llm_tools": False,
        "dashboard": False,
    }
    assert entry.runtime_data.window_weeks == 6


@pytest.mark.parametrize(
    ("stored", "chosen", "ticked"),
    [
        # Before 0.3 there was no plan and no Ubisoft+ Classics: Ultimate ticks it.
        ({}, "ultimate", ["console", "pc", "ea_play", "ubisoft"]),
        # Left out with Ultimate chosen, it stays out.
        ({"tier": "ultimate"}, "ultimate", ["console", "pc", "ea_play"]),
        # A bigger plan ticks what it adds.
        (
            {"tier": "premium", "platforms": ["console", "pc"]},
            "ultimate",
            ["console", "pc", "ea_play", "ubisoft"],
        ),
        ({"tier": "pc_game_pass", "platforms": ["pc"]}, "ultimate", ["console", "pc", "ubisoft"]),
        # A smaller plan keeps what it has of the choice.
        ({"tier": "ultimate", "platforms": ["pc"]}, "premium", ["pc"]),
    ],
)
async def test_options_tick_what_a_plan_adds(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    stored: dict[str, Any],
    chosen: str,
    ticked: list[str],
) -> None:
    """The form keeps the chosen platforms and ticks the ones the new plan adds."""
    entry = make_entry(**stored)
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"tier": chosen})
    platforms = next(key for key in result["data_schema"].schema if str(key) == "platforms")
    assert platforms.default() == ticked
    hass.config_entries.options.async_abort(result["flow_id"])


async def test_options_offer_only_the_platforms_of_the_plan(
    hass: HomeAssistant, catalog: FakeCatalog
) -> None:
    """With PC Game Pass there is no console and no Ubisoft+ to choose."""
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"tier": "pc_game_pass"}
    )
    schema = result["data_schema"].schema
    platforms = next(key for key in schema if str(key) == "platforms")
    assert schema[platforms].config["options"] == ["pc", "ea_play"]
    # The chosen platforms the plan has stay chosen.
    assert platforms.default() == ["pc", "ea_play"]

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "platforms": ["pc"],
            "window_weeks": 4,
            "include_dlc": False,
            "scan_interval": 6,
            "catalog_details": False,
        },
    )
    await hass.async_block_till_done()
    assert entry.options["tier"] == "pc_game_pass"
    assert entry.options["platforms"] == ["pc"]
    assert entry.runtime_data.tier == "pc_game_pass"
