"""Subscription tiers: which lists, platforms and pass dates belong to each plan.

Microsoft sells Game Pass Ultimate, PC Game Pass, Premium and Essential. xbox.com reads
its game lists from the undocumented "sigls" endpoint, version 3, with the platform and
the plan of the visitor (``platformContext``, ``subscriptionContext``). This module holds
the same lists, as the page used them on 2026-12-19, and the pass ids whose entry and
exit dates count for each plan.
"""

from __future__ import annotations

from typing import Final, NamedTuple

from .const import (
    LIST_CATALOG,
    LIST_COMING,
    LIST_LEAVING,
    LIST_NEW,
    LIST_POPULAR,
    PLATFORM_CONSOLE,
    PLATFORM_EA_PLAY,
    PLATFORM_PC,
    PLATFORM_UBISOFT,
    SOURCE_PLATFORMS,
    TIER_ESSENTIAL,
    TIER_PC,
    TIER_PREMIUM,
    TIER_ULTIMATE,
)

# Pass product ids, as they appear in the per-pass dates of a product
# (PassMetadataByPassProductId). xbox.com names the first five as plans.
PASS_ULTIMATE: Final = "CFQ7TTC0KHS0"
PASS_PREMIUM: Final = "CFQ7TTC0P85B"
PASS_ESSENTIAL: Final = "CFQ7TTC0K5DJ"
PASS_PC: Final = "CFQ7TTC0KGQ8"
# Game Pass for Console, no longer sold; its dates are the console dates of Ultimate.
PASS_CONSOLE: Final = "CFQ7TTC0K6L8"
PASS_EA_PLAY: Final = "CFQ7TTC0K5DH"
PASS_UBISOFT_CONSOLE: Final = "CFQ7TTBZT8K1"
PASS_UBISOFT_PC: Final = "CFQ7TTBZT8LN"
# Other ids also occur (free play days, single offers); they are ignored.

# The pass a plan's lists are asked for with.
TIER_PASS: Final[dict[str, str]] = {
    TIER_ULTIMATE: PASS_ULTIMATE,
    TIER_PC: PASS_PC,
    TIER_PREMIUM: PASS_PREMIUM,
    TIER_ESSENTIAL: PASS_ESSENTIAL,
}

# The platforms (each with its own device) that come with a plan. Ubisoft+ Classics
# belongs to Ultimate; PC Game Pass and Premium hold some of its games, which show up
# in their PC and console lists.
TIER_PLATFORMS: Final[dict[str, tuple[str, ...]]] = {
    TIER_ULTIMATE: (PLATFORM_CONSOLE, PLATFORM_PC, PLATFORM_EA_PLAY, PLATFORM_UBISOFT),
    TIER_PC: (PLATFORM_PC, PLATFORM_EA_PLAY),
    TIER_PREMIUM: (PLATFORM_CONSOLE, PLATFORM_PC),
    TIER_ESSENTIAL: (PLATFORM_CONSOLE, PLATFORM_PC),
}

# Plans that include streaming from the cloud. PC Game Pass does not.
CLOUD_TIERS: Final = frozenset({TIER_ULTIMATE, TIER_PREMIUM, TIER_ESSENTIAL})

# Platforms whose view is built from the dates of one catalog list, not from separate
# lists of new, coming and leaving games.
DATED_PLATFORMS: Final = frozenset({PLATFORM_EA_PLAY, PLATFORM_UBISOFT})

# Plans without lists of leaving and popular games of their own. They use the lists of
# Ultimate, narrowed to the plan's catalog, and find leaving games from the exit dates
# of the plan's pass as well.
NARROWED_TIERS: Final = frozenset({TIER_PREMIUM, TIER_ESSENTIAL})

# What platformContext says for each platform of a list.
PLATFORM_CONTEXT: Final[dict[str, str]] = {
    PLATFORM_CONSOLE: "ConsoleGen8;ConsoleGen9",
    PLATFORM_PC: "pc",
}


class Sigl(NamedTuple):
    """One list of xbox.com: its id, for which platform and for which pass."""

    id: str
    platform: str
    subscription: str

    @property
    def key(self) -> str:
        """A string naming the list with its context."""
        return f"{self.id}/{self.platform}/{self.subscription}"


# List ids of xbox.com (xgpcatPopulate-2025.js), checked on 2026-12-19.
_ALL_GAMES = "97c6c862-d28a-4907-a3d5-c401f2296a53"
_ALL_GAMES_PC = "609d944c-d395-4c0a-9ea4-e9f39b52c1ad"
_ALL_GAMES_PREMIUM = "09a72c0d-c466-426a-9580-b78955d8173a"
_ALL_GAMES_ESSENTIAL = "34031711-5a70-4196-bab7-45757dc2294e"
_RECENTLY_ADDED = "06323672-b8c8-43cc-b0de-32d5a9834749"
_COMING_CONSOLE = "095bda36-f5cd-43f2-9ee1-0a72f371fb96"
_COMING_PC = "4165f752-d702-49c8-886b-fb57936f6bae"
_COMING_PREMIUM = "f7534504-9c98-45aa-b8e9-95670783bc03"
_LEAVING_CONSOLE = "393f05bf-e596-4ef6-9487-6d4fa0eab987"
_LEAVING_PC = "cc7fc951-d00f-410e-9e02-5e4628e04163"
_POPULAR_CONSOLE = "eab7757c-ff70-45af-bfa6-79d3cfb2bf81"
_POPULAR_PC = "a884932a-f02b-40c8-a903-a008c23b1df1"
_EA_PLAY_CONSOLE = "b8900d09-a491-44cc-916e-32b5acae621b"
_EA_PLAY_PC = "1d33fbb9-b895-4732-a8ca-a55c8b99fa2c"
_UBISOFT = "66ec875c-a391-44f5-9a54-a28bd6f976ce"

# The first check of a new entry: the console catalog of Ultimate exists in every
# market that has Game Pass.
CATALOG_CHECK: Final = Sigl(_ALL_GAMES, PLATFORM_CONSOLE, PASS_ULTIMATE)

# Bumped when the lists behind a view change, so that the next check learns them again
# without announcing their games. 2: sigls v3 with plans (0.3.0).
LISTS_VERSION: Final = 2


def _console_and_pc(tier: str) -> dict[str, dict[str, Sigl]]:
    sub = TIER_PASS[tier]
    c, p = PLATFORM_CONSOLE, PLATFORM_PC
    if tier == TIER_ULTIMATE:
        return {
            c: {
                LIST_CATALOG: Sigl(_ALL_GAMES, c, sub),
                LIST_NEW: Sigl(_RECENTLY_ADDED, c, sub),
                LIST_COMING: Sigl(_COMING_CONSOLE, c, sub),
                LIST_LEAVING: Sigl(_LEAVING_CONSOLE, c, sub),
                LIST_POPULAR: Sigl(_POPULAR_CONSOLE, c, sub),
            },
            p: {
                LIST_CATALOG: Sigl(_ALL_GAMES, p, sub),
                LIST_NEW: Sigl(_RECENTLY_ADDED, p, sub),
                LIST_COMING: Sigl(_COMING_PC, p, sub),
                # xbox.com asks for this one with PC Game Pass; with Ultimate it is empty.
                LIST_LEAVING: Sigl(_LEAVING_PC, p, PASS_PC),
                LIST_POPULAR: Sigl(_POPULAR_PC, p, sub),
            },
        }
    if tier == TIER_PC:
        return {
            p: {
                LIST_CATALOG: Sigl(_ALL_GAMES_PC, p, sub),
                LIST_NEW: Sigl(_RECENTLY_ADDED, p, sub),
                LIST_COMING: Sigl(_COMING_PC, p, sub),
                LIST_LEAVING: Sigl(_LEAVING_PC, p, sub),
                LIST_POPULAR: Sigl(_POPULAR_PC, p, sub),
            },
        }
    # Premium and Essential have their own catalog and "recently added" list. Their
    # leaving and popular games come from the lists of Ultimate, which holds all their
    # games, narrowed to the plan's catalog; their leaving games are also found from
    # the exit dates of their pass. xbox.com shows no coming games for Essential; the
    # list of Premium holds only the games of the pass it is asked for (13 with
    # Ultimate, 12 with PC Game Pass, 1 with Premium, 0 with Essential on 2026-12-19),
    # so it serves Essential too.
    catalog = _ALL_GAMES_PREMIUM if tier == TIER_PREMIUM else _ALL_GAMES_ESSENTIAL
    lists: dict[str, dict[str, Sigl]] = {}
    for platform, leaving, popular in (
        (c, Sigl(_LEAVING_CONSOLE, c, PASS_ULTIMATE), Sigl(_POPULAR_CONSOLE, c, PASS_ULTIMATE)),
        (p, Sigl(_LEAVING_PC, p, PASS_PC), Sigl(_POPULAR_PC, p, PASS_ULTIMATE)),
    ):
        lists[platform] = {
            LIST_CATALOG: Sigl(catalog, platform, sub),
            LIST_NEW: Sigl(_RECENTLY_ADDED, platform, sub),
            LIST_COMING: Sigl(_COMING_PREMIUM, platform, sub),
            LIST_LEAVING: leaving,
            LIST_POPULAR: popular,
        }
    return lists


def tier_lists(tier: str, platforms: list[str]) -> dict[str, dict[str, Sigl]]:
    """The lists to read for a plan and its chosen platforms."""
    platforms = tier_platforms(tier, platforms)
    lists = {p: kinds for p, kinds in _console_and_pc(tier).items() if p in platforms}
    # EA Play and Ubisoft+ Classics have separate store ids on console and PC; their
    # console ids are used when console is chosen too, so that a game is listed once.
    side = PLATFORM_CONSOLE if PLATFORM_CONSOLE in platforms else PLATFORM_PC
    if PLATFORM_EA_PLAY in platforms:
        ea_list = _EA_PLAY_CONSOLE if side == PLATFORM_CONSOLE else _EA_PLAY_PC
        lists[PLATFORM_EA_PLAY] = {LIST_CATALOG: Sigl(ea_list, side, TIER_PASS[tier])}
    if PLATFORM_UBISOFT in platforms:
        lists[PLATFORM_UBISOFT] = {LIST_CATALOG: Sigl(_UBISOFT, side, TIER_PASS[tier])}
    return {p: lists[p] for p in SOURCE_PLATFORMS if p in lists}


def tier_platforms(tier: str, selected: list[str]) -> list[str]:
    """The chosen platforms that the plan includes, in display order."""
    allowed = TIER_PLATFORMS.get(tier, TIER_PLATFORMS[TIER_ULTIMATE])
    return [p for p in SOURCE_PLATFORMS if p in selected and p in allowed]


def pass_ids(platform: str, tier: str) -> tuple[str, ...]:
    """The passes whose dates count for a platform of a plan, the first one first."""
    if platform == PLATFORM_EA_PLAY:
        # The PC ids of EA Play games carry only the PC Game Pass dates.
        return (PASS_EA_PLAY, PASS_PC)
    if platform == PLATFORM_UBISOFT:
        return (PASS_UBISOFT_CONSOLE, PASS_UBISOFT_PC)
    if tier == TIER_ULTIMATE:
        own = PASS_CONSOLE if platform == PLATFORM_CONSOLE else PASS_PC
        return (own, PASS_ULTIMATE)
    return (TIER_PASS[tier],)


# Passes whose exit means a game leaves Ultimate. Premium and Essential are left out:
# a game can leave them and stay in Ultimate.
ULTIMATE_EXIT_PASSES: Final = (
    PASS_CONSOLE,
    PASS_PC,
    PASS_ULTIMATE,
    PASS_EA_PLAY,
    PASS_UBISOFT_CONSOLE,
    PASS_UBISOFT_PC,
)
