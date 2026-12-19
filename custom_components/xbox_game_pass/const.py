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

PLATFORM_CONSOLE: Final = "console"
PLATFORM_PC: Final = "pc"
PLATFORM_EA_PLAY: Final = "ea_play"
PLATFORM_ALL: Final = "all"

# The platforms that have their own catalog at Microsoft, in display order.
SOURCE_PLATFORMS: Final = (PLATFORM_CONSOLE, PLATFORM_PC, PLATFORM_EA_PLAY)

DEFAULT_PLATFORMS: Final = list(SOURCE_PLATFORMS)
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

# Game Pass catalog lists ("sigls"), as the Xbox apps and xbox.com use them.
# They are not documented by Microsoft. The ids were verified on 2026-12-18.
SIGL_IDS: Final[dict[str, dict[str, str]]] = {
    PLATFORM_CONSOLE: {
        LIST_CATALOG: "f6f1f99f-9b49-4ccd-b3bf-4d9767a77f5e",
        LIST_NEW: "f13cf6b4-57e6-4459-89df-6aec18cf0538",
        LIST_COMING: "095bda36-f5cd-43f2-9ee1-0a72f371fb96",
        LIST_LEAVING: "393f05bf-e596-4ef6-9487-6d4fa0eab987",
        LIST_POPULAR: "eab7757c-ff70-45af-bfa6-79d3cfb2bf81",
    },
    PLATFORM_PC: {
        LIST_CATALOG: "fdd9e2a7-0fee-49f6-ad69-4354098401ff",
        LIST_NEW: "163cdff5-442e-4957-97f5-1050a3546511",
        LIST_COMING: "4165f752-d702-49c8-886b-fb57936f6bae",
        LIST_LEAVING: "cc7fc951-d00f-410e-9e02-5e4628e04163",
        LIST_POPULAR: "a884932a-f02b-40c8-a903-a008c23b1df1",
    },
    PLATFORM_EA_PLAY: {
        LIST_CATALOG: "b8900d09-a491-44cc-916e-32b5acae621b",
    },
}

# Pass product ids in the per-pass entry and exit dates of a product. Checked against
# ConsoleComingSoonDate (console) and PCComingSoonDate (PC) of the same products, and
# for EA Play against all products of the EA Play list. Other ids (Premium and PC
# variants) also occur; they are not needed here.
PASS_IDS: Final[dict[str, tuple[str, ...]]] = {
    PLATFORM_CONSOLE: ("CFQ7TTC0K6L8",),
    PLATFORM_PC: ("CFQ7TTC0KGQ8",),
    PLATFORM_EA_PLAY: ("CFQ7TTC0K5DH",),
}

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
