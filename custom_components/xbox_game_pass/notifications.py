"""Who sends the reminders: the automations behind the news entities, and their blueprint.

Reminders reach people through an automation, normally one made from the notification
blueprint. The dashboard asks here whether such an automation exists for a platform,
so that it can point to the blueprint when none does. An automation made from an older
copy of the blueprint does not handle reminders; a repair replaces that copy with the
one that ships with the integration.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components.automation import DATA_COMPONENT, automations_with_blueprint
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.automation.helpers import async_get_blueprints
from homeassistant.components.blueprint import Blueprint
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import yaml as yaml_util

from .const import (
    BLUEPRINT_FILE,
    BLUEPRINT_REQUIRED_INPUTS,
    DOMAIN,
    EVENT_REMINDER,
    ISSUE_BLUEPRINT_OUTDATED,
    PLATFORM_ALL,
)
from .entity import news_entity_id

_LOGGER = logging.getLogger(__name__)

BUNDLED_BLUEPRINT = Path(__file__).parent / "blueprints" / BLUEPRINT_FILE
LEARN_MORE_URL = "https://github.com/DarthSonic/ha-game-pass#reminders"


def _as_set(value: Any) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, list | tuple | set):
        return {str(item) for item in value}
    return set()


def _triggers(config: dict[str, Any]) -> list[Any]:
    triggers = config.get("triggers", config.get("trigger")) or []
    return triggers if isinstance(triggers, list) else [triggers]


def handles_reminders(
    config: dict[str, Any], entity_ids: set[str], event_type: str = EVENT_REMINDER
) -> bool:
    """True when an automation config has a trigger for these news of these entities."""
    for trigger in _triggers(config):
        if not isinstance(trigger, dict) or trigger.get("enabled", True) is False:
            continue
        kind = trigger.get("trigger", trigger.get("platform"))
        if kind == "event.received":
            targets = _as_set((trigger.get("target") or {}).get("entity_id"))
            types = _as_set((trigger.get("options") or {}).get("event_type"))
            if targets & entity_ids and event_type in types:
                return True
        elif kind == "state" and _as_set(trigger.get("entity_id")) & entity_ids:
            # A state trigger without attribute fires on every event of the entity.
            attribute = trigger.get("attribute")
            wanted = _as_set(trigger.get("to"))
            if attribute is None or (
                attribute == "event_type" and (not wanted or event_type in wanted)
            ):
                return True
    return False


def reminder_listeners(
    hass: HomeAssistant,
    entry_id: str,
    platforms: list[str],
    event_type: str = EVENT_REMINDER,
) -> dict[str, bool]:
    """For each platform: does a switched-on automation send its reminders?

    A reminder fires on the platform's news entity and on the one of all platforms,
    so an automation on either of them counts. The departures of watched games
    ('watchlist') are sent the same way.
    """
    configs: list[dict[str, Any]] = []
    component = hass.data.get(DATA_COMPONENT)
    for automation in component.entities if component is not None else []:
        state = hass.states.get(automation.entity_id)
        config = getattr(automation, "raw_config", None)
        if state is not None and state.state == STATE_ON and isinstance(config, dict):
            configs.append(config)
    all_platforms = news_entity_id(hass, entry_id, PLATFORM_ALL)
    result: dict[str, bool] = {}
    for platform in platforms:
        ids = {i for i in (news_entity_id(hass, entry_id, platform), all_platforms) if i}
        result[platform] = any(handles_reminders(config, ids, event_type) for config in configs)
    return result


def is_our_blueprint(blueprint: Blueprint) -> bool:
    """True for a copy of this integration's notification blueprint."""
    source = str(blueprint.metadata.get("source_url") or "").lower().rstrip("/")
    return "/ha-game-pass/" in source and source.endswith(f"/{BLUEPRINT_FILE}")


async def async_outdated_blueprints(hass: HomeAssistant) -> list[str]:
    """Paths of copies of the blueprint that automations use and that are too old."""
    if "automation" not in hass.config.components:
        return []
    found = await async_get_blueprints(hass).async_get_blueprints()
    outdated: list[str] = []
    for raw_path, blueprint in found.items():
        if not isinstance(blueprint, Blueprint) or not is_our_blueprint(blueprint):
            continue
        if all(name in blueprint.inputs for name in BLUEPRINT_REQUIRED_INPUTS):
            continue
        path = raw_path.replace("\\", "/")
        if automations_with_blueprint(hass, path):
            outdated.append(path)
    return sorted(outdated)


async def async_check_blueprints(hass: HomeAssistant) -> None:
    """Raise the repair issue while an automation uses an old copy, else remove it."""
    outdated = await async_outdated_blueprints(hass)
    if not outdated:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_BLUEPRINT_OUTDATED)
        return
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_BLUEPRINT_OUTDATED,
        is_fixable=True,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_BLUEPRINT_OUTDATED,
        translation_placeholders={"paths": ", ".join(outdated)},
        learn_more_url=LEARN_MORE_URL,
    )


async def async_update_blueprints(hass: HomeAssistant) -> list[str]:
    """Replace every old copy in use with the bundled blueprint; returns their paths.

    Home Assistant reloads the automations that use a replaced blueprint. Their inputs
    stay as they are; new inputs take their defaults.
    """
    outdated = await async_outdated_blueprints(hass)
    if outdated:
        data = await hass.async_add_executor_job(yaml_util.load_yaml_dict, BUNDLED_BLUEPRINT)
        blueprints = async_get_blueprints(hass)
        for path in outdated:
            blueprint = Blueprint(
                data, path=path, expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA
            )
            await blueprints.async_add_blueprint(blueprint, path, allow_override=True)
            _LOGGER.info("Replaced the Game Pass notification blueprint %s", path)
    ir.async_delete_issue(hass, DOMAIN, ISSUE_BLUEPRINT_OUTDATED)
    return outdated
