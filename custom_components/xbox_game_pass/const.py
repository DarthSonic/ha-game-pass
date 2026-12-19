"""Constants for the Xbox Game Pass integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "xbox_game_pass"

CONF_MARKET: Final = "market"
CONF_LANGUAGE: Final = "language"
CONF_PLATFORMS: Final = "platforms"
CONF_WINDOW_WEEKS: Final = "window_weeks"
CONF_INCLUDE_DLC: Final = "include_dlc"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_CATALOG_DETAILS: Final = "catalog_details"
CONF_TIER: Final = "tier"

PLATFORM_CONSOLE: Final = "console"
PLATFORM_PC: Final = "pc"
PLATFORM_EA_PLAY: Final = "ea_play"
PLATFORM_UBISOFT: Final = "ubisoft"
PLATFORM_ALL: Final = "all"

# The platforms that have their own catalog at Microsoft, in display order.
SOURCE_PLATFORMS: Final = (PLATFORM_CONSOLE, PLATFORM_PC, PLATFORM_EA_PLAY, PLATFORM_UBISOFT)

# For entries without stored platforms. New entries get all platforms of their plan;
# Ubisoft+ Classics came in 0.3 and is not added to older entries on its own, so they
# get no news of it out of the blue.
DEFAULT_PLATFORMS: Final = [PLATFORM_CONSOLE, PLATFORM_PC, PLATFORM_EA_PLAY]

# Game Pass plans. Ultimate holds everything; it is the default and what 0.2 showed.
TIER_ULTIMATE: Final = "ultimate"
TIER_PC: Final = "pc_game_pass"
TIER_PREMIUM: Final = "premium"
TIER_ESSENTIAL: Final = "essential"
TIERS: Final = (TIER_ULTIMATE, TIER_PC, TIER_PREMIUM, TIER_ESSENTIAL)
DEFAULT_TIER: Final = TIER_ULTIMATE

# Key of the switch that limits the recommendations to cloud games.
CLOUD_FILTER_KEY: Final = "cloud_filter"
DEFAULT_WINDOW_WEEKS: Final = 4
DEFAULT_INCLUDE_DLC: Final = False
DEFAULT_SCAN_INTERVAL_HOURS: Final = 6
DEFAULT_CATALOG_DETAILS: Final = True
MIN_WINDOW_WEEKS: Final = 1
MAX_WINDOW_WEEKS: Final = 12
MIN_SCAN_INTERVAL_HOURS: Final = 1
MAX_SCAN_INTERVAL_HOURS: Final = 24

# Product details rarely change; they are fetched again after this long.
DETAILS_MAX_AGE: Final = timedelta(hours=24)
# A refresh is scheduled this long after a known arrival or departure time.
PRECISE_REFRESH_DELAY: Final = timedelta(minutes=10)
# "added" events are only sent for games that joined at most this long ago, so
# that a larger window or a re-listed old game does not announce old games.
ADDED_EVENT_MAX_AGE: Final = timedelta(days=7)

LIST_CATALOG: Final = "catalog"
LIST_NEW: Final = "new"
LIST_COMING: Final = "coming"
LIST_LEAVING: Final = "leaving"
LIST_POPULAR: Final = "popular"

# The game lists of each plan and the passes whose dates count are in tiers.py.

# Microsoft uses 9998-12-30 for "coming, date not announced yet".
TBA_YEAR: Final = 9000

EVENT_ADDED: Final = "added"
EVENT_ANNOUNCED: Final = "announced"
EVENT_LEAVING: Final = "leaving"
# A game someone asked to be reminded of arrived on the platform of the reminder.
EVENT_REMINDER: Final = "reminder"
EVENT_TYPES: Final = [EVENT_ADDED, EVENT_ANNOUNCED, EVENT_LEAVING, EVENT_REMINDER]

# The notification blueprint. A copy ships with the integration, so that a repair can
# replace an older imported copy; tests keep it equal to the one in blueprints/.
BLUEPRINT_FILE: Final = "game_pass_news.yaml"
BLUEPRINT_SOURCE_URL: Final = (
    "https://github.com/DarthSonic/ha-game-pass/blob/main/"
    "blueprints/automation/xbox_game_pass/game_pass_news.yaml"
)
# Inputs a copy of the blueprint needs to handle everything the integration sends.
BLUEPRINT_REQUIRED_INPUTS: Final = ("reminders",)
ISSUE_BLUEPRINT_OUTDATED: Final = "blueprint_outdated"

FILTER_ALL: Final = "all"

# Markets where Game Pass is sold. The config flow also accepts any other country.
GAME_PASS_MARKETS: Final = [
    "AR",
    "AT",
    "AU",
    "BE",
    "BR",
    "CA",
    "CH",
    "CL",
    "CO",
    "CZ",
    "DE",
    "DK",
    "ES",
    "FI",
    "FR",
    "GB",
    "GR",
    "HK",
    "HU",
    "IE",
    "IL",
    "IN",
    "IT",
    "JP",
    "KR",
    "MX",
    "NL",
    "NO",
    "NZ",
    "PL",
    "PT",
    "SA",
    "AE",
    "SE",
    "SG",
    "SK",
    "TR",
    "TW",
    "US",
    "ZA",
]

STRATEGY_URL: Final = "/xbox_game_pass_frontend"
STRATEGY_FILE: Final = "xbox-game-pass-strategy.js"

# Calendar event titles. Entity names, states and attributes are translated by
# Home Assistant; calendar events are plain text, so they are kept here.
CALENDAR_TEXT: Final[dict[str, dict[str, str]]] = {
    "en": {
        "added": "New on Game Pass: {title}",
        "coming": "Coming to Game Pass: {title}",
        "leaving": "Leaving Game Pass: {title}",
        "genres": "Genres",
        "platforms": "Platforms",
        "store": "Store",
    },
    "de": {
        "added": "Neu im Game Pass: {title}",
        "coming": "Kommt in den Game Pass: {title}",
        "leaving": "Verlässt den Game Pass: {title}",
        "genres": "Genres",
        "platforms": "Plattformen",
        "store": "Store",
    },
}
