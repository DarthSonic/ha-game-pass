"""The Xbox Game Pass integration."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import DOMAIN, STRATEGY_FILE, STRATEGY_URL
from .coordinator import STORE_VERSION, GamePassCoordinator
from .websocket import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type GamePassConfigEntry = ConfigEntry[GamePassCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard strategy and the game card to the frontend."""
    async_register_websocket_commands(hass)
    await _async_register_frontend(hass)
    return True


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Offer the dashboard as 'Xbox Game Pass' in the new-dashboard dialog."""
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        return
    integration = await async_get_integration(hass, DOMAIN)
    folder = Path(__file__).parent / "frontend"
    # The content hash in the URL makes browsers and the Companion app load a changed
    # file at once, also when the version stays the same (a manual copy, a beta).
    digest = await hass.async_add_executor_job(_file_digest, folder / STRATEGY_FILE)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STRATEGY_URL, str(folder), cache_headers=False)]
    )
    add_extra_js_url(hass, f"{STRATEGY_URL}/{STRATEGY_FILE}?v={integration.version}-{digest}")


def _file_digest(path: Path) -> str:
    """A short hash of a file's content."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


async def async_setup_entry(hass: HomeAssistant, entry: GamePassConfigEntry) -> bool:
    """Set up Game Pass from a config entry."""
    coordinator = GamePassCoordinator(hass, entry)
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GamePassConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the stored lists and details of a removed entry."""
    await Store(hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
