"""The Xbox Game Pass integration."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.automation import EVENT_AUTOMATION_RELOADED
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import (
    CLOUD_FILTER_KEY,
    CONF_DASHBOARD,
    DEFAULT_DASHBOARD,
    DOMAIN,
    PLATFORM_ALL,
    STRATEGY_FILE,
    STRATEGY_URL,
    SUPPORT_FILE,
    WATCH_INSTALLED_KEY,
)
from .coordinator import STORE_VERSION, GamePassCoordinator
from .notifications import async_check_blueprints
from .services import async_register_services
from .websocket import async_register_websocket_commands

try:
    from .dashboard import async_show_dashboard
except ImportError:
    # It builds on inner parts of Home Assistant; without them only the sidebar entry is missing.
    async_show_dashboard = None

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [
    Platform.CALENDAR,
    Platform.EVENT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TODO,
]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
# The files of the frontend folder that the dashboard loads: the strategy and its footer with
# the page, and the trailer player (HLS_URL in the strategy) when it is needed. Only these are
# served, each at its own path, so the notes and the licence beside hls.js, and any file added
# to the folder later, are not.
FRONTEND_MODULES = (STRATEGY_FILE, SUPPORT_FILE)
FRONTEND_FILES = (*FRONTEND_MODULES, "vendor/hls.min.js")

type GamePassConfigEntry = ConfigEntry[GamePassCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard strategy and the game card to the frontend; register actions."""
    async_register_services(hass)
    async_register_websocket_commands(hass)
    await _async_register_frontend(hass)

    async def check_blueprints(_: HomeAssistant | Event) -> None:
        try:
            await async_check_blueprints(hass)
        except HomeAssistantError as err:
            _LOGGER.debug("The notification blueprints could not be checked: %s", err)

    # Automations load during startup; check them once all are there, and after
    # every reload (saving one in the editor reloads it, too).
    async_at_started(hass, check_blueprints)
    hass.bus.async_listen(EVENT_AUTOMATION_RELOADED, check_blueprints)
    return True


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Offer the dashboard as 'Xbox Game Pass' in the new-dashboard dialog."""
    if getattr(hass, "http", None) is None or "frontend" not in hass.config.components:
        return
    integration = await async_get_integration(hass, DOMAIN)
    folder = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(f"{STRATEGY_URL}/{name}", str(folder / name), cache_headers=False)
            for name in FRONTEND_FILES
        ]
    )
    for name in FRONTEND_MODULES:
        # The content hash in the URL makes browsers and the Companion app load a changed
        # file at once, also when the version stays the same (a manual copy, a beta).
        digest = await hass.async_add_executor_job(_file_digest, folder / name)
        add_extra_js_url(hass, f"{STRATEGY_URL}/{name}?v={integration.version}-{digest}")


def _file_digest(path: Path) -> str:
    """A short hash of a file's content."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


async def async_setup_entry(hass: HomeAssistant, entry: GamePassConfigEntry) -> bool:
    """Set up Game Pass from a config entry."""
    coordinator = GamePassCoordinator(hass, entry)
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    _async_remove_stale(hass, entry, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # The consoles of the Xbox integration are there once Home Assistant has started.
    @callback
    def start_installed_sync(_: HomeAssistant) -> None:
        coordinator.async_start_installed_sync()

    entry.async_on_unload(async_at_started(hass, start_installed_sync))
    await _async_add_dashboard(hass, entry)
    return True


async def _async_add_dashboard(hass: HomeAssistant, entry: GamePassConfigEntry) -> None:
    """Show the dashboard in the sidebar, unless it is switched off in the options.

    Whatever goes wrong here costs only the sidebar entry, never the setup.
    """
    if not entry.options.get(CONF_DASHBOARD, DEFAULT_DASHBOARD):
        return
    if async_show_dashboard is None:
        _LOGGER.warning("The dashboard cannot be added on its own; add it under Dashboards")
        return
    try:
        remove = await async_show_dashboard(hass, entry.entry_id)
    except Exception:
        _LOGGER.warning(
            "The dashboard cannot be added on its own; add it under Dashboards", exc_info=True
        )
        return
    if remove is not None:
        entry.async_on_unload(remove)


def _async_remove_stale(
    hass: HomeAssistant, entry: GamePassConfigEntry, coordinator: GamePassCoordinator
) -> None:
    """Remove the devices of platforms that are no longer chosen or in the plan.

    Their entities would otherwise stay as unavailable, for example the console after
    a change to PC Game Pass; the cloud filter goes with a plan without cloud gaming,
    the filling of the watchlist from the consoles without the console catalog. The
    minimum rating of 0.3 is gone: the recommendations rank by a weighted rating, and a
    floor could only cut the end of a list that starts with the best.
    """
    devices = dr.async_get(hass)
    wanted = {(DOMAIN, f"{entry.entry_id}_{p}") for p in coordinator.view_platforms}
    for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
        if not device.identifiers & wanted:
            devices.async_remove_device(device.id)
    entities = er.async_get(hass)
    for key, kept in (
        (CLOUD_FILTER_KEY, coordinator.has_cloud),
        (WATCH_INSTALLED_KEY, coordinator.can_watch_installed),
    ):
        unique_id = f"{entry.entry_id}_{PLATFORM_ALL}_{key}"
        if not kept and (entity_id := entities.async_get_entity_id("switch", DOMAIN, unique_id)):
            entities.async_remove(entity_id)
    unique_id = f"{entry.entry_id}_{PLATFORM_ALL}_min_rating"
    if entity_id := entities.async_get_entity_id("number", DOMAIN, unique_id):
        entities.async_remove(entity_id)


async def async_unload_entry(hass: HomeAssistant, entry: GamePassConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_save()
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the stored lists and details of a removed entry."""
    await Store(hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()
