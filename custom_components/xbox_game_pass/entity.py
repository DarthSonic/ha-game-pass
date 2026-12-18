"""Base entity of the Xbox Game Pass integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GamePassCoordinator, PlatformView

STORE_PAGES = {
    "console": "https://www.xbox.com/xbox-game-pass/games",
    "pc": "https://www.xbox.com/xbox-game-pass/games/pc",
    "ea_play": "https://www.xbox.com/xbox-game-pass/ea-play",
    "all": "https://www.xbox.com/xbox-game-pass",
}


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
            translation_key=platform,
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
