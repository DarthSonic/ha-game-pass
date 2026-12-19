"""Repairs: replace an older copy of the notification blueprint."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.components.repairs import RepairsFlow, RepairsFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .notifications import async_outdated_blueprints, async_update_blueprints


class BlueprintRepairFlow(RepairsFlow):
    """Asks once, then writes the bundled blueprint over the old copies."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> RepairsFlowResult:
        """Start with the confirmation."""
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> RepairsFlowResult:
        """Show the copies that will be replaced; replace them when confirmed."""
        if user_input is not None:
            try:
                await async_update_blueprints(self.hass)
            except (HomeAssistantError, OSError) as err:
                return self.async_abort(
                    reason="update_failed", description_placeholders={"error": str(err)}
                )
            return self.async_create_entry(data={})
        outdated = await async_outdated_blueprints(self.hass)
        return self.async_show_form(
            step_id="confirm",
            data_schema=probatio.Schema({}),
            description_placeholders={"paths": ", ".join(outdated) or "–"},
        )


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str | int | float | None] | None
) -> RepairsFlow:
    """The flow behind the 'blueprint outdated' issue."""
    return BlueprintRepairFlow()
