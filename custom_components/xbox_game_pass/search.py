"""Questions about the catalog: the lists of games, a search by title and the search page.

The actions, the Assist blueprint and the tools for AI agents answer from here, and the
search page of the dashboard (websocket command search_catalog).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any
from weakref import WeakKeyDictionary

from homeassistant.util import dt as dt_util

from .const import (
    LIST_COMING,
    LIST_LEAVING,
    LIST_NEW,
    PLATFORM_EA_PLAY,
    PLATFORM_PC,
    SOURCE_PLATFORMS,
    TIER_ESSENTIAL,
    TIER_PC,
    TIER_PREMIUM,
    TIER_ULTIMATE,
)
from .coordinator import Entry
from .watchlist import (
    STATUS_AVAILABLE,
    STATUS_COMING,
    STATUS_GONE,
    STATUS_LEAVING,
    find_game,
    normalize_title,
    same_game_key,
    similar_games,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from .coordinator import GamePassCoordinator, GamePassData, WatchState
    from .models import Game

# The lists a question can ask for.
LISTS = (LIST_NEW, LIST_COMING, LIST_LEAVING)
# How many games a list answer holds at most, and by default.
MAX_GAMES = 50
DEFAULT_GAMES = 10
# How many titles an unclear search offers.
MAX_MATCHES = 5
# Ultimate, and PC Game Pass on PC: the console part needs Ultimate.
PLAN_BOTH = "both"
# Which product of a game answers a search: a departure first, as within one product.
_STATUS_ORDER = (STATUS_LEAVING, STATUS_AVAILABLE, STATUS_COMING, STATUS_GONE)


def platform_chosen(coordinator: GamePassCoordinator, platform: str) -> bool:
    """Whether the entry shows this platform (or "all")."""
    return platform in coordinator.view_platforms


def needed_plan(game: Game, game_pass: list[str]) -> str | None:
    """The smallest plan that has the game on these platforms; None when it is on none.

    The same rule as the plan tags of the dashboard.
    """
    if not game_pass:
        return None
    tiers = game.tiers()
    if TIER_ESSENTIAL in tiers:
        return TIER_ESSENTIAL
    if TIER_PREMIUM in tiers:
        return TIER_PREMIUM
    # EA Play comes with Ultimate and PC Game Pass, also when Microsoft lists only Ultimate.
    on_pc = PLATFORM_PC in game_pass or PLATFORM_EA_PLAY in game_pass
    if on_pc and (TIER_PC in tiers or game.ea_play or PLATFORM_EA_PLAY in game_pass):
        return TIER_PC if all(p == PLATFORM_PC for p in game_pass) else PLAN_BOTH
    return TIER_ULTIMATE


def game_summary(coordinator: GamePassCoordinator, entry: Entry) -> dict[str, Any]:
    """What a spoken or written answer needs of a game in a list."""
    game = entry.game
    return {
        "id": game.id,
        "title": game.title,
        "url": game.store_url(coordinator.locale),
        "game_pass": list(entry.game_pass),
        "date": entry.date.isoformat() if entry.date else None,
        "date_tba": entry.tba,
        "exit": entry.exit.isoformat() if entry.exit else None,
        "day_one": entry.day_one,
        "plan": needed_plan(game, entry.game_pass),
        "cloud": game.has_cloud(coordinator.tier),
        "genres": list(game.genres),
        "rating": game.rating,
        "watched": coordinator.watch_item(game.id) is not None,
    }


def list_games(
    coordinator: GamePassCoordinator, kind: str, platform: str, limit: int = DEFAULT_GAMES
) -> dict[str, Any]:
    """The first games of one list of a platform (or of all), with their number.

    A game Microsoft sells separately for PC ("… (PC)") counts once, with the platforms
    of both products.
    """
    view = coordinator.data.views[platform]
    games: dict[str, dict[str, Any]] = {}
    for entry in getattr(view, kind):
        summary = game_summary(coordinator, entry)
        key = same_game_key(entry.game.title)
        if (first := games.get(key)) is None:
            games[key] = summary
            continue
        first["game_pass"] = [
            p for p in SOURCE_PLATFORMS if p in first["game_pass"] or p in summary["game_pass"]
        ]
    found = list(games.values())
    return {
        "list": kind,
        "platform": platform,
        "your_plan": coordinator.tier,
        "window_weeks": coordinator.window_weeks,
        "total": len(found),
        "games": found[:limit],
    }


def _product_states(
    coordinator: GamePassCoordinator, game: Game, games: list[Game]
) -> list[WatchState]:
    """The states of every product of the game ("… (PC)" next to the console product)."""
    key = same_game_key(game.title)
    products = [game, *(g for g in games if g.id != game.id and same_game_key(g.title) == key)]
    return [coordinator.game_state(g.id) for g in products]


def _best(states: list[WatchState]) -> WatchState:
    """The state that answers for the game: available before leaving, coming and gone."""
    return min(states, key=lambda s: _STATUS_ORDER.index(s.status))


def search_game(
    coordinator: GamePassCoordinator, title: str, *, with_status: bool = False
) -> dict[str, Any]:
    """Whether the game of a title is on Game Pass, coming or leaving, and where.

    found is False when no game or more than one fits; matches then names the games
    that start with the title, or contain it. With with_status, each match is the title
    with the status of its game, so that an agent does not take found False for "not on
    Game Pass".
    """
    games = coordinator.known_games()
    game = find_game(title, games)
    if game is None:
        similar = similar_games(title, games)
        shown = similar[:MAX_MATCHES]
        return {
            "found": False,
            "query": title,
            "your_plan": coordinator.tier,
            "total_matches": len(similar),
            "matches": [
                {"title": g.title, "status": _best(_product_states(coordinator, g, games)).status}
                for g in shown
            ]
            if with_status
            else [g.title for g in shown],
        }
    # Every product of the game: one answers, and products in the same state add their
    # platforms ("… (PC)" next to the console product).
    states = _product_states(coordinator, game, games)
    state = _best(states)
    result: dict[str, Any] = {"found": True, "query": title, "status": state.status}
    if state.entry is not None and state.status != STATUS_GONE:
        result.update(game_summary(coordinator, state.entry))
        alike = [s.entry for s in states if s.status == state.status and s.entry is not None]
        result["game_pass"] = [
            p for p in SOURCE_PLATFORMS if any(p in entry.game_pass for entry in alike)
        ]
    else:
        result.update(
            {
                "id": game.id,
                "title": game.title,
                "url": game.store_url(coordinator.locale),
                "game_pass": [],
                "watched": coordinator.watch_item(game.id) is not None,
            }
        )
    result["your_plan"] = coordinator.tier
    return result


def days_left(exit_date: datetime) -> int:
    """Days until a game leaves, counted in local dates; 0 on its last day."""
    return max((dt_util.as_local(exit_date).date() - dt_util.now().date()).days, 0)


# --- the search page of the dashboard -------------------------------------------------

# The filters of the search page. The values chosen in one filter are alternatives, and
# the filters narrow the result together; the "flags" are switches that each narrow it.
GROUP_PLATFORM = "platform"
GROUP_FLAGS = "flags"
SEARCH_GROUPS = (
    GROUP_PLATFORM,
    "status",
    "plan",
    "genre",
    "device",
    "publisher",
    "developer",
    "year",
    "age",
    "rating",
    "size",
    "price",
    GROUP_FLAGS,
)
SORTS = ("title", "rating", "added", "released")
DEFAULT_SORT = "title"
MAX_QUERY = 100
STATUS_NEW = "new"
FLAG_CLOUD = "cloud"
FLAG_DAY_ONE = "day_one"
FLAG_WATCHED = "watched"
PRICE_FREE = "free"
# A new or leaving game can be played now, too: "available" holds them.
_STATUSES = (STATUS_AVAILABLE, STATUS_NEW, STATUS_LEAVING, STATUS_COMING)
_PLANS = (TIER_ESSENTIAL, TIER_PREMIUM, TIER_PC, PLAN_BOTH, TIER_ULTIMATE)
# Where a game plays; streaming is the cloud switch, which knows the plan.
_DEVICES = ("xbox_series", "xbox_one", "pc", "handheld")
_RATINGS = ("4.5", "4", "3", "low", "none")
_SIZES = ("s", "m", "l", "xl")
_SIZE_LIMITS_GB = (10, 50, 100)
_GIB = 1024**3
# Release years outside these are placeholders of the store.
_FIRST_YEAR = 1970
_YEARS_AHEAD = 2
# Round prices for the limits of the price filter, times a power of ten.
_ROUND = (1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10)
_NUMBER = re.compile(r"\d+")
# Filters with many values list the most frequent first, the others by name or order.
_BY_COUNT = ("publisher", "developer")


@dataclass(slots=True)
class _Place:
    """A product on the pass of one platform: there (maybe new), announced or leaving."""

    present: bool
    new: Entry | None
    coming: Entry | None
    leaving: Entry | None


@dataclass(slots=True)
class _Product:
    """A product of the catalog, ready to be filtered."""

    game: Game
    title: str
    text: str
    places: dict[str, _Place]
    values: dict[str, tuple[str, ...]]


@dataclass(slots=True)
class _Row:
    """A product as the platforms asked for show it."""

    product: _Product
    status: str
    game_pass: list[str]
    date: datetime | None
    exit: datetime | None
    tba: bool
    day_one: bool
    values: dict[str, tuple[str, ...]]
    relevance: int = 0


@dataclass(slots=True)
class _Index:
    """The products of one state of the data, and the values of every filter in order."""

    data: GamePassData
    products: list[_Product]
    price_limits: list[float]
    order: dict[str, list[str]] = field(default_factory=dict)


# Built once for each state of the coordinator's data, on the first search.
_INDEXES: WeakKeyDictionary[GamePassCoordinator, _Index] = WeakKeyDictionary()


def _rating_band(rating: float | None) -> str:
    if rating is None or rating <= 0:
        return "none"
    if rating >= 4.5:
        return "4.5"
    if rating >= 4:
        return "4"
    return "3" if rating >= 3 else "low"


def _size_band(size_bytes: int) -> str:
    size = size_bytes / _GIB
    for band, limit in zip(_SIZES, _SIZE_LIMITS_GB, strict=False):
        if size < limit:
            return band
    return _SIZES[-1]


def _round_price(value: float) -> float:
    scale = 10 ** math.floor(math.log10(value))
    rounded = round(min((r * scale for r in _ROUND), key=lambda c: abs(c - value)), 2)
    return int(rounded) if rounded == int(rounded) else rounded


def _price_limits(prices: list[float]) -> list[float]:
    """The limits of the price filter: the quartiles of the store prices, rounded.

    So they suit every currency, from a few euros to thousands of yen.
    """
    if len(prices) < 4:
        return []
    limits: list[float] = []
    for share in (0.25, 0.5, 0.75):
        value = _round_price(prices[min(len(prices) - 1, int(len(prices) * share))])
        if not limits or value > limits[-1]:
            limits.append(value)
    return limits


def _price_band(price: float | None, limits: list[float]) -> tuple[str, ...]:
    if price is None:
        return ()
    if price == 0:
        return (PRICE_FREE,)
    if not limits:
        return ()
    band = next((i for i, limit in enumerate(limits) if price < limit), len(limits))
    return (str(band),)


def _age_key(value: str) -> tuple[int, str]:
    numbers = _NUMBER.findall(value)
    return (int(numbers[0]) if numbers else 999, value.casefold())


def _name(value: str | None) -> tuple[str, ...]:
    """A publisher or developer as one value; the store has names with stray spaces and breaks."""
    name = " ".join((value or "").split())
    return (name,) if name else ()


def _merge_spellings(products: list[_Product]) -> None:
    """One value per publisher and developer, whatever the case.

    Microsoft writes some names in several ways ("Ubisoft", "UBISOFT"): the spelling most
    games have stands for all of them, and of equally common ones not the one in capitals.
    """
    for group in _BY_COUNT:
        spellings: dict[str, Counter[str]] = {}
        for product in products:
            for value in product.values[group]:
                spellings.setdefault(value.casefold(), Counter())[value] += 1
        chosen = {
            key: min(counts.items(), key=lambda item: (-item[1], item[0].isupper(), item[0]))[0]
            for key, counts in spellings.items()
        }
        for product in products:
            product.values[group] = tuple(chosen[v.casefold()] for v in product.values[group])


def _values(game: Game) -> dict[str, tuple[str, ...]]:
    """The values of a game that do not depend on the platforms asked for."""
    year = game.release_date.year if game.release_date else None
    last_year = dt_util.utcnow().year + _YEARS_AHEAD
    return {
        "genre": tuple(game.genres),
        "device": tuple(d for d in _DEVICES if d in game.platforms),
        "publisher": _name(game.publisher),
        "developer": _name(game.developer),
        "year": (str(year),) if year and _FIRST_YEAR <= year <= last_year else (),
        "age": (game.age_rating,) if game.age_rating else (),
        "rating": (_rating_band(game.rating),),
        "size": (_size_band(game.size_bytes),) if game.size_bytes else (),
    }


def _row(product: _Product, platforms: list[str], tier: str, watched: set[str]) -> _Row | None:
    """The product on these platforms, by the rules of game_state; None when on none."""
    places = [(p, product.places[p]) for p in platforms if p in product.places]
    if not places:
        return None
    game = product.game
    game_pass = [p for p, _ in places]
    present = [p for p, place in places if place.present]
    new = [place.new for _, place in places if place.new is not None]
    coming = [place.coming for _, place in places if place.coming is not None]
    leaving = [place.leaving for _, place in places if place.leaving is not None]
    tba = False
    exit_date = None
    if leaving or present:
        status = STATUS_LEAVING if leaving else STATUS_NEW if new else STATUS_AVAILABLE
        statuses: tuple[str, ...] = (
            STATUS_AVAILABLE,
            *((STATUS_NEW,) if new else ()),
            *((STATUS_LEAVING,) if leaving else ()),
        )
        dates = [e.date for e in new if e.date is not None]
        date = max(dates) if dates else game.entry_date((present or game_pass)[0], tier)
        exits = [e.exit for e in leaving if e.exit is not None]
        exit_date = min(exits) if exits else None
    else:
        status = STATUS_COMING
        statuses = (STATUS_COMING,)
        dates = [e.date for e in coming if e.date is not None]
        date = min(dates) if dates else None
        tba = date is None and all(e.tba for e in coming)
    day_one = any(e.day_one for e in coming) or any(game.is_day_one(p, tier) for p in present)
    plan = needed_plan(game, game_pass)
    flags = (
        *((FLAG_CLOUD,) if game.has_cloud(tier) else ()),
        *((FLAG_DAY_ONE,) if day_one else ()),
        *((FLAG_WATCHED,) if game.id in watched else ()),
    )
    values = {
        **product.values,
        GROUP_PLATFORM: tuple(game_pass),
        "status": statuses,
        "plan": (plan,) if plan else (),
        GROUP_FLAGS: flags,
    }
    return _Row(product, status, game_pass, date, exit_date, tba, day_one, values)


def _index(coordinator: GamePassCoordinator) -> _Index | None:
    """The products of the chosen catalogs that the search page finds."""
    data = coordinator.data
    if data is None:
        return None
    cached = _INDEXES.get(coordinator)
    if cached is not None and cached.data is data:
        return cached
    now = dt_util.utcnow()
    chosen = [p for p in SOURCE_PLATFORMS if p in coordinator.platforms]
    lists = [
        (
            platform,
            set(view.catalog_ids),
            {e.game.id: e for e in view.new},
            {e.game.id: e for e in view.coming},
            {e.game.id: e for e in view.leaving},
        )
        for platform in chosen
        if (view := data.views.get(platform)) is not None
    ]
    products: list[_Product] = []
    for game in coordinator.known_games():
        if game.is_dlc and not coordinator.include_dlc:
            continue
        gid = game.id
        places: dict[str, _Place] = {}
        for platform, catalog, new, coming, leaving in lists:
            announced = coming.get(gid)
            departs = leaving.get(gid)
            fresh = new.get(gid)
            # As in game_state: an announced game is not there yet, nor one listed early.
            present = (
                announced is None
                and (gid in catalog or fresh is not None)
                and coordinator.has_arrived(gid, platform, now)
            )
            if present or announced is not None or departs is not None:
                places[platform] = _Place(present, fresh if present else None, announced, departs)
        if not places:
            continue
        names = (game.title, game.developer or "", game.publisher or "")
        products.append(
            _Product(
                game,
                normalize_title(game.title),
                " ".join(normalize_title(name) for name in names if name),
                places,
                _values(game),
            )
        )
    _merge_spellings(products)
    limits = _price_limits(sorted(p.game.price for p in products if p.game.price))
    for product in products:
        product.values["price"] = _price_band(product.game.price, limits)
    index = _Index(data, products, limits)
    index.order = _orders(coordinator, index, chosen)
    _INDEXES[coordinator] = index
    return index


def _orders(
    coordinator: GamePassCoordinator, index: _Index, chosen: list[str]
) -> dict[str, list[str]]:
    """The values of every filter that some product has, in the order they are listed."""
    counts: dict[str, Counter[str]] = {group: Counter() for group in SEARCH_GROUPS}
    for product in index.products:
        row = _row(product, chosen, coordinator.tier, set())
        if row is None:
            continue
        for group in SEARCH_GROUPS:
            counts[group].update(row.values[group])

    def fixed(group: str, values: tuple[str, ...] | list[str]) -> list[str]:
        return [v for v in values if counts[group][v]]

    bands = [PRICE_FREE, *(str(i) for i in range(len(index.price_limits) + 1))]
    order = {
        GROUP_PLATFORM: chosen,
        "status": fixed("status", _STATUSES),
        "plan": fixed("plan", _PLANS),
        "genre": sorted(counts["genre"], key=str.casefold),
        "device": fixed("device", _DEVICES),
        "year": sorted(counts["year"], reverse=True),
        "age": sorted(counts["age"], key=_age_key),
        "rating": fixed("rating", _RATINGS),
        "size": fixed("size", _SIZES),
        "price": fixed("price", bands),
        GROUP_FLAGS: [
            *((FLAG_CLOUD,) if coordinator.has_cloud else ()),
            FLAG_DAY_ONE,
            FLAG_WATCHED,
        ],
    }
    for group in _BY_COUNT:
        order[group] = sorted(counts[group], key=lambda v, c=counts[group]: (-c[v], v.casefold()))
    return order


def _passes(group: str, wanted: set[str], values: tuple[str, ...]) -> bool:
    if group == GROUP_FLAGS:
        return wanted.issubset(values)
    return not wanted.isdisjoint(values)


def _relevance(product: _Product, phrase: str, words: list[str]) -> int:
    """How well a title fits the typed text: the same, starting so, all words, elsewhere."""
    if not words:
        return 0
    if product.title == phrase:
        return 0
    if product.title.startswith(phrase):
        return 1
    return 2 if all(word in product.title for word in words) else 3


def _sort_key(sort: str) -> Callable[[_Row], tuple[Any, ...]]:
    def key(row: _Row) -> tuple[Any, ...]:
        game = row.product.game
        first: tuple[Any, ...] = ()
        if sort == "rating":
            first = (game.rating is None, -(game.rating or 0), -(game.rating_count or 0))
        elif sort == "added":
            # The games there now, the last added first; then the announced ones, the next first.
            coming = row.status == STATUS_COMING
            stamp = row.date.timestamp() if row.date else None
            first = (coming, stamp is None, (stamp if coming else -stamp) if stamp else 0.0)
        elif sort == "released":
            stamp = game.release_date.timestamp() if game.release_date else None
            first = (stamp is None, -(stamp or 0.0))
        return (row.relevance, *first, game.title.casefold(), game.id)

    return key


def _partial(coordinator: GamePassCoordinator) -> str | None:
    """Why the search may miss games: the catalog's details are off, or still loading."""
    if not coordinator.loads_catalog:
        return "off"
    return "loading" if coordinator.catalog_loading else None


def catalog_search(
    coordinator: GamePassCoordinator,
    query: str = "",
    filters: dict[str, list[str]] | None = None,
    sort: str = DEFAULT_SORT,
    offset: int = 0,
    limit: int = 20,
    facets: bool = True,
) -> dict[str, Any]:
    """One page of the games that fit a text and filters, with the values of the filters.

    The text is looked for in titles, developers and publishers. With facets every filter
    lists its values with the number of games each would show, the other filters as they
    are set (so the values of one filter are alternatives to each other).
    """
    result: dict[str, Any] = {
        "total": 0,
        "offset": offset,
        "games": [],
        "partial": _partial(coordinator),
    }
    index = _index(coordinator)
    if index is None:
        return result
    tier = coordinator.tier
    chosen = index.order[GROUP_PLATFORM]
    selected = {g: set(v) for g, v in (filters or {}).items() if g in SEARCH_GROUPS and v}
    # The platforms decide how a game shows: there, coming or leaving, and since when.
    asked = selected.pop(GROUP_PLATFORM, set())
    platforms = [p for p in chosen if p in asked] or chosen
    watched = {item.game_id for item in coordinator.watchlist}
    words = normalize_title(query[:MAX_QUERY]).split()
    phrase = " ".join(words)
    matched = [p for p in index.products if all(word in p.text for word in words)]

    counts: dict[str, Counter[str]] = {group: Counter() for group in SEARCH_GROUPS}
    found: list[_Row] = []
    for product in matched:
        row = _row(product, platforms, tier, watched)
        if row is None:
            continue
        failing = [g for g, wanted in selected.items() if not _passes(g, wanted, row.values[g])]
        if not failing:
            row.relevance = _relevance(product, phrase, words)
            found.append(row)
            if facets:
                for group in SEARCH_GROUPS:
                    if group != GROUP_PLATFORM:
                        counts[group].update(row.values[group])
        elif facets and len(failing) == 1 and failing[0] != GROUP_FLAGS:
            # Only this filter keeps it out: one more of its values would show it.
            counts[failing[0]].update(row.values[failing[0]])

    found.sort(key=_sort_key(sort))
    games: list[dict[str, Any]] = []
    for row in found[offset : offset + limit]:
        entry = Entry(
            row.product.game,
            date=row.date,
            exit=row.exit,
            tba=row.tba,
            day_one=row.day_one,
            game_pass=row.game_pass,
        )
        data = coordinator.attributes(entry)
        data["status"] = row.status
        if row.exit is not None:
            data["days_left"] = days_left(row.exit)
        games.append(data)
    result.update(total=len(found), games=games)
    if not facets:
        return result

    if len(chosen) > 1:
        # Each platform alone, the other filters as they are.
        for platform in chosen:
            for product in matched:
                row = _row(product, [platform], tier, watched)
                if row is not None and all(
                    _passes(g, wanted, row.values[g]) for g, wanted in selected.items()
                ):
                    counts[GROUP_PLATFORM][platform] += 1
    result["facets"] = {
        group: [[value, counts[group][value]] for value in values]
        for group, values in index.order.items()
        if len(values) > 1 or (group == GROUP_FLAGS and values)
    }
    result["price_limits"] = index.price_limits
    result["currency"] = index.data.currency
    return result
