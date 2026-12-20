"""Actions that answer questions about the catalog, for automations and Assist."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import probatio
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, PLATFORM_ALL, SOURCE_PLATFORMS
from .search import (
    DEFAULT_GAMES,
    LISTS,
    MAX_GAMES,
    MAX_QUERY,
    list_games,
    platform_chosen,
    search_game,
)

if TYPE_CHECKING:
    from .coordinator import GamePassCoordinator

SERVICE_GET_GAMES = "get_games"
SERVICE_SEARCH = "search"
ATTR_LIST = "list"
ATTR_PLATFORM = "platform"
ATTR_LIMIT = "limit"
ATTR_TITLE = "title"

GET_GAMES_SCHEMA = probatio.Schema(
    {
        probatio.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        probatio.Required(ATTR_LIST): probatio.In(LISTS),
        probatio.Optional(ATTR_PLATFORM, default=PLATFORM_ALL): probatio.In(
            [PLATFORM_ALL, *SOURCE_PLATFORMS]
        ),
        probatio.Optional(ATTR_LIMIT, default=DEFAULT_GAMES): probatio.All(
            probatio.Coerce(int), probatio.Range(min=1, max=MAX_GAMES)
        ),
    }
)
SEARCH_SCHEMA = probatio.Schema(
    {
        probatio.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
        # Cut, not refused: a long spoken sentence then answers "not found", not an error.
        probatio.Required(ATTR_TITLE): probatio.All(cv.string, lambda title: title[:MAX_QUERY]),
    }
)


def coordinator_for(hass: HomeAssistant, entry_id: str | None) -> GamePassCoordinator:
    """The coordinator of the given entry, or of the first one that is loaded."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if entry_id:
        entries = [entry for entry in entries if entry.entry_id == entry_id]
    if not entries or entries[0].runtime_data.data is None:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_entry")
    return entries[0].runtime_data


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""

    async def get_games(call: ServiceCall) -> ServiceResponse:
        coordinator = coordinator_for(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        platform = call.data[ATTR_PLATFORM]
        if not platform_chosen(coordinator, platform):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="platform_not_chosen",
                translation_placeholders={"platform": platform},
            )
        result: dict[str, Any] = list_games(
            coordinator, call.data[ATTR_LIST], platform, call.data[ATTR_LIMIT]
        )
        return result

    async def search(call: ServiceCall) -> ServiceResponse:
        coordinator = coordinator_for(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        result: dict[str, Any] = search_game(coordinator, call.data[ATTR_TITLE])
        return result

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_GAMES,
        get_games,
        schema=GET_GAMES_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEARCH,
        search,
        schema=SEARCH_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )
