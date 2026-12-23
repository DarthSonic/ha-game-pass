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
    CONF_DASHBOARD,
    CONF_INCLUDE_DLC,
    CONF_LANGUAGE,
    CONF_LLM_TOOLS,
    CONF_MARKET,
    CONF_PLATFORMS,
    CONF_SCAN_INTERVAL,
    CONF_TIER,
    CONF_WINDOW_WEEKS,
    DEFAULT_CATALOG_DETAILS,
    DEFAULT_DASHBOARD,
    DEFAULT_INCLUDE_DLC,
    DEFAULT_LLM_TOOLS,
    DEFAULT_PLATFORMS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DEFAULT_TIER,
    DEFAULT_WINDOW_WEEKS,
    DOMAIN,
    GAME_PASS_MARKETS,
    MAX_SCAN_INTERVAL_HOURS,
    MAX_WINDOW_WEEKS,
    MIN_SCAN_INTERVAL_HOURS,
    MIN_WINDOW_WEEKS,
    TIERS,
)
from .tiers import CATALOG_CHECK, TIER_PLATFORMS, tier_platforms


def _tier_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=list(TIERS), mode=SelectSelectorMode.LIST, translation_key="tier"
        )
    )


def _default_platforms(
    tier: str, selected: list[str] | None = None, before: str | None = None
) -> list[str]:
    """The platforms ticked in the form for a plan.

    Chosen platforms the plan includes stay chosen, and those the plan adds to what the
    plan before offered are ticked too. An entry from before 0.3 has no plan stored; it
    was offered console, PC and EA Play, so Ultimate ticks Ubisoft+ Classics for it.
    """
    if not selected:
        return list(TIER_PLATFORMS[tier])
    offered = TIER_PLATFORMS.get(before or "", DEFAULT_PLATFORMS)
    added = [p for p in TIER_PLATFORMS[tier] if p not in offered]
    return tier_platforms(tier, [*selected, *added]) or list(TIER_PLATFORMS[tier])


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
            tier = user_input.get(CONF_TIER, DEFAULT_TIER)
            client = GamePassClient(async_get_clientsession(self.hass), market, language)
            try:
                catalog = await client.async_get_list(CATALOG_CHECK)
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
                            CONF_TIER: tier,
                            CONF_PLATFORMS: _default_platforms(tier),
                            CONF_WINDOW_WEEKS: DEFAULT_WINDOW_WEEKS,
                            CONF_INCLUDE_DLC: DEFAULT_INCLUDE_DLC,
                            CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_HOURS,
                            CONF_CATALOG_DETAILS: DEFAULT_CATALOG_DETAILS,
                            CONF_LLM_TOOLS: DEFAULT_LLM_TOOLS,
                            CONF_DASHBOARD: DEFAULT_DASHBOARD,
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
                probatio.Required(CONF_TIER, default=DEFAULT_TIER): _tier_selector(),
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
    """The plan first, then its platforms, the time window and the update interval."""

    _tier: str = DEFAULT_TIER

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the plan, which decides the platforms on offer."""
        if user_input is not None:
            tier = user_input.get(CONF_TIER, DEFAULT_TIER)
            self._tier = tier if tier in TIERS else DEFAULT_TIER
            return await self.async_step_settings()
        tier = self.config_entry.options.get(CONF_TIER, DEFAULT_TIER)
        schema = probatio.Schema(
            {
                probatio.Required(
                    CONF_TIER, default=tier if tier in TIERS else DEFAULT_TIER
                ): _tier_selector()
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)

    async def async_step_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the options of the chosen plan."""
        errors: dict[str, str] = {}
        tier = self._tier
        if user_input is not None:
            platforms = tier_platforms(tier, user_input.get(CONF_PLATFORMS) or [])
            if not platforms:
                errors[CONF_PLATFORMS] = "no_platform"
            else:
                return self.async_create_entry(
                    data={
                        CONF_TIER: tier,
                        CONF_PLATFORMS: platforms,
                        CONF_WINDOW_WEEKS: int(user_input[CONF_WINDOW_WEEKS]),
                        CONF_INCLUDE_DLC: bool(user_input[CONF_INCLUDE_DLC]),
                        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                        CONF_CATALOG_DETAILS: bool(user_input[CONF_CATALOG_DETAILS]),
                        CONF_LLM_TOOLS: bool(user_input[CONF_LLM_TOOLS]),
                        CONF_DASHBOARD: bool(user_input[CONF_DASHBOARD]),
                    }
                )

        options = self.config_entry.options
        schema = probatio.Schema(
            {
                probatio.Required(
                    CONF_PLATFORMS,
                    default=_default_platforms(
                        tier, options.get(CONF_PLATFORMS), options.get(CONF_TIER)
                    ),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(TIER_PLATFORMS[tier]),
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
                probatio.Required(
                    CONF_LLM_TOOLS, default=options.get(CONF_LLM_TOOLS, DEFAULT_LLM_TOOLS)
                ): BooleanSelector(),
                probatio.Required(
                    CONF_DASHBOARD, default=options.get(CONF_DASHBOARD, DEFAULT_DASHBOARD)
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema, errors=errors)
