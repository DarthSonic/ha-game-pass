"""Config and options flow."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.xbox_game_pass.api import GamePassClient, GamePassError
from custom_components.xbox_game_pass.const import DOMAIN

from .conftest import FakeCatalog, make_entry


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
    assert defaults == {"market": "AT", "language": "de-AT"}

    with patch("custom_components.xbox_game_pass.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"market": "at", "language": "de"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Xbox Game Pass AT"
    assert result["data"] == {"market": "AT", "language": "de-AT"}
    assert result["options"]["window_weeks"] == 4
    assert result["result"].unique_id == "at_de-at"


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
    values = {
        "platforms": [],
        "window_weeks": 6.0,
        "include_dlc": True,
        "scan_interval": 3.0,
        "catalog_details": False,
    }
    result = await hass.config_entries.options.async_configure(result["flow_id"], values)
    assert result["errors"] == {"platforms": "no_platform"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**values, "platforms": ["pc", "console"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {
        "platforms": ["console", "pc"],
        "window_weeks": 6,
        "include_dlc": True,
        "scan_interval": 3,
        "catalog_details": False,
    }
    assert entry.runtime_data.window_weeks == 6
