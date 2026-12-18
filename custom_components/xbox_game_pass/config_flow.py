"""Config and options flow of the Xbox Game Pass integration."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .api import GamePassClient, GamePassError, market_language
from .const import (
    CONF_CATALOG_DETAILS,
    CONF_INCLUDE_DLC,
    CONF_LANGUAGE,
    CONF_MARKET,
    CONF_PLATFORMS,
    CONF_SCAN_INTERVAL,
    CONF_WINDOW_WEEKS,
    DEFAULT_CATALOG_DETAILS,
    DEFAULT_INCLUDE_DLC,
    DEFAULT_PLATFORMS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DEFAULT_WINDOW_WEEKS,
    DOMAIN,
    GAME_PASS_MARKETS,
    LIST_CATALOG,
    MAX_SCAN_INTERVAL_HOURS,
    MAX_WINDOW_WEEKS,
    MIN_SCAN_INTERVAL_HOURS,
    MIN_WINDOW_WEEKS,
    PLATFORM_CONSOLE,
    SIGL_IDS,
    SOURCE_PLATFORMS,
)


class GamePassConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up Game Pass for one market and language."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for market and language; both default to the Home Assistant settings."""
        errors: dict[str, str] = {}
        if user_input is not None:
            market = user_input[CONF_MARKET].strip().upper()
            language = user_input[CONF_LANGUAGE].strip()
            locale = market_language(market, language)
            await self.async_set_unique_id(f"{market}_{locale}".lower())
            self._abort_if_unique_id_configured()
            client = GamePassClient(async_get_clientsession(self.hass), market, language)
            try:
                catalog = await client.async_get_list(SIGL_IDS[PLATFORM_CONSOLE][LIST_CATALOG])
            except GamePassError:
                errors["base"] = "cannot_connect"
            else:
                if not catalog:
                    errors[CONF_MARKET] = "no_catalog"
                else:
                    return self.async_create_entry(
                        title=f"Xbox Game Pass {market}",
                        data={CONF_MARKET: market, CONF_LANGUAGE: locale},
                        options={
                            CONF_PLATFORMS: DEFAULT_PLATFORMS,
                            CONF_WINDOW_WEEKS: DEFAULT_WINDOW_WEEKS,
                            CONF_INCLUDE_DLC: DEFAULT_INCLUDE_DLC,
                            CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_HOURS,
                            CONF_CATALOG_DETAILS: DEFAULT_CATALOG_DETAILS,
                        },
                    )

        market = (self.hass.config.country or "US").upper()
        language = market_language(market, self.hass.config.language or "en")
        schema = probatio.Schema(
            {
                probatio.Required(CONF_MARKET, default=market): SelectSelector(
                    SelectSelectorConfig(
                        options=sorted({*GAME_PASS_MARKETS, market}),
                        custom_value=True,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                probatio.Required(CONF_LANGUAGE, default=language): TextSelector(),
            }
        )
        if user_input is not None:
            schema = self.add_suggested_values_to_schema(schema, user_input)
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> GamePassOptionsFlow:
        """Options of an entry."""
        return GamePassOptionsFlow()


class GamePassOptionsFlow(OptionsFlowWithReload):
    """Platforms, time window and update interval."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Show the options."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not user_input.get(CONF_PLATFORMS):
                errors[CONF_PLATFORMS] = "no_platform"
            else:
                return self.async_create_entry(
                    data={
                        CONF_PLATFORMS: [
                            p for p in SOURCE_PLATFORMS if p in user_input[CONF_PLATFORMS]
                        ],
                        CONF_WINDOW_WEEKS: int(user_input[CONF_WINDOW_WEEKS]),
                        CONF_INCLUDE_DLC: bool(user_input[CONF_INCLUDE_DLC]),
                        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                        CONF_CATALOG_DETAILS: bool(user_input[CONF_CATALOG_DETAILS]),
                    }
                )

        options = self.config_entry.options
        schema = probatio.Schema(
            {
                probatio.Required(
                    CONF_PLATFORMS, default=options.get(CONF_PLATFORMS, DEFAULT_PLATFORMS)
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(SOURCE_PLATFORMS),
                        multiple=True,
                        mode=SelectSelectorMode.LIST,
                        translation_key="platforms",
                    )
                ),
                probatio.Required(
                    CONF_WINDOW_WEEKS, default=options.get(CONF_WINDOW_WEEKS, DEFAULT_WINDOW_WEEKS)
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_WINDOW_WEEKS,
                        max=MAX_WINDOW_WEEKS,
                        step=1,
                        mode=NumberSelectorMode.SLIDER,
                    )
                ),
                probatio.Required(
                    CONF_INCLUDE_DLC, default=options.get(CONF_INCLUDE_DLC, DEFAULT_INCLUDE_DLC)
                ): BooleanSelector(),
                probatio.Required(
                    CONF_SCAN_INTERVAL,
                    default=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL_HOURS,
                        max=MAX_SCAN_INTERVAL_HOURS,
                        step=1,
                        mode=NumberSelectorMode.SLIDER,
                        unit_of_measurement="h",
                    )
                ),
                probatio.Required(
                    CONF_CATALOG_DETAILS,
                    default=options.get(CONF_CATALOG_DETAILS, DEFAULT_CATALOG_DETAILS),
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
