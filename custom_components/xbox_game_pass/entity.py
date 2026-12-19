"""Base entity of the Xbox Game Pass integration."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, PLATFORM_PC, TIER_ESSENTIAL, TIER_PREMIUM
from .coordinator import GamePassCoordinator, PlatformView

# Key of the event entities that fire the news of a platform.
NEWS_KEY = "game_news"


def news_entity_id(hass: HomeAssistant, entry_id: str, platform: str) -> str | None:
    """The entity id of a platform's news entity, as the user may have renamed it."""
    return er.async_get(hass).async_get_entity_id(
        "event", DOMAIN, f"{entry_id}_{platform}_{NEWS_KEY}"
    )


STORE_PAGES = {
    "console": "https://www.xbox.com/xbox-game-pass/games",
    "pc": "https://www.xbox.com/xbox-game-pass/games/pc",
    "ea_play": "https://www.xbox.com/xbox-game-pass/ea-play",
    "ubisoft": "https://www.xbox.com/xbox-game-pass/games#ubisoftclassics",
    "all": "https://www.xbox.com/xbox-game-pass",
}


def device_key(platform: str, tier: str) -> str:
    """The translation key of a platform's device name.

    The PC games of Premium and Essential are not PC Game Pass, so their device is
    called "Game Pass PC".
    """
    if platform == PLATFORM_PC and tier in (TIER_PREMIUM, TIER_ESSENTIAL):
        return "plan_pc"
    return platform


class GamePassEntity(CoordinatorEntity[GamePassCoordinator]):
    """An entity of one Game Pass platform, or of all platforms together."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GamePassCoordinator, platform: str, key: str) -> None:
        """Set up the entity for a platform."""
        super().__init__(coordinator)
        self.game_pass_platform = platform
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{platform}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_{platform}")},
            translation_key=device_key(platform, coordinator.tier),
            entry_type=DeviceEntryType.SERVICE,
            manufacturer="Microsoft",
            model=coordinator.client.market,
            configuration_url=STORE_PAGES.get(platform),
        )

    @property
    def view(self) -> PlatformView | None:
        """The data of this entity's platform."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.views.get(self.game_pass_platform)
