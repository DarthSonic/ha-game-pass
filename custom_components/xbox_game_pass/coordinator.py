"""Fetches the Game Pass lists, keeps product details and detects changes."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    HYDRATION_MOBILE,
    HYDRATION_REMOTE,
    GamePassClient,
    GamePassError,
    GamePassMarketError,
)
from .const import (
    ADDED_EVENT_MAX_AGE,
    CONF_CATALOG_DETAILS,
    CONF_INCLUDE_DLC,
    CONF_LANGUAGE,
    CONF_MARKET,
    CONF_PLATFORMS,
    CONF_SCAN_INTERVAL,
    CONF_TIER,
    CONF_WINDOW_WEEKS,
    DEFAULT_CATALOG_DETAILS,
    DEFAULT_INCLUDE_DLC,
    DEFAULT_PLATFORMS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DEFAULT_TIER,
    DEFAULT_WINDOW_WEEKS,
    DETAILS_MAX_AGE,
    DOMAIN,
    EVENT_ADDED,
    EVENT_ANNOUNCED,
    EVENT_LEAVING,
    EVENT_REMINDER,
    FILTER_ALL,
    LIST_CATALOG,
    LIST_COMING,
    LIST_LEAVING,
    LIST_NEW,
    LIST_POPULAR,
    PLATFORM_ALL,
    PRECISE_REFRESH_DELAY,
    SOURCE_PLATFORMS,
    TIER_ULTIMATE,
    TIERS,
)
from .models import Game, GameMedia, image_url, parse_game, parse_media
from .tiers import (
    CLOUD_TIERS,
    DATED_PLATFORMS,
    LISTS_VERSION,
    NARROWED_TIERS,
    TIER_PLATFORMS,
    Sigl,
    tier_lists,
    tier_platforms,
)

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
# Without a list of leaving games, an exit date this close counts as leaving.
LEAVING_HORIZON = timedelta(days=45)
# A coming game stays "coming" for a short while after its date, until Microsoft
# moves it to the "recently added" list.
COMING_GRACE = timedelta(hours=12)
CATALOG_CHUNK = 200
RECOMMENDATIONS_LIMIT = 25
# Details of opened games kept in memory (full description, screenshots, trailers).
MEDIA_CACHE_SIZE = 100

type EventListener = Callable[[str, list[dict[str, Any]], dict[str, Any]], None]


class ReminderError(Exception):
    """A reminder cannot be set; the code says why."""

    def __init__(self, code: str) -> None:
        """Remember the code."""
        super().__init__(code)
        self.code = code


@dataclass(slots=True)
class Reminder:
    """Someone wants to know when a game arrives on one platform."""

    game_id: str
    platform: str
    title: str
    image: str | None
    url: str
    created: datetime

    def to_dict(self) -> dict[str, Any]:
        """Serialize for the store."""
        return {
            "game_id": self.game_id,
            "platform": self.platform,
            "title": self.title,
            "image": self.image,
            "url": self.url,
            "created": self.created.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Reminder:
        """Read from the store."""
        created = dt_util.parse_datetime(str(data.get("created") or "")) or dt_util.utcnow()
        return cls(
            game_id=str(data["game_id"]),
            platform=str(data["platform"]),
            title=str(data.get("title") or data["game_id"]),
            image=data.get("image"),
            url=str(data.get("url") or ""),
            created=created,
        )


@dataclass(slots=True)
class Entry:
    """A game as it appears in one list of one platform (or of all platforms)."""

    game: Game
    date: datetime | None = None
    exit: datetime | None = None
    tba: bool = False
    day_one: bool = False
    game_pass: list[str] = field(default_factory=list)

    def as_attribute(self, locale: str, tier: str = TIER_ULTIMATE) -> dict[str, Any]:
        """Attribute dictionary of this entry, for the plan of the entry."""
        return self.game.as_attribute(
            locale,
            date=self.date,
            exit_date=self.exit,
            tba=self.tba,
            day_one=self.day_one,
            game_pass=self.game_pass,
            tier=tier,
        )


@dataclass(slots=True)
class PlatformView:
    """Everything shown for one platform, or for all platforms together."""

    platform: str
    catalog_ids: list[str] = field(default_factory=list)
    new: list[Entry] = field(default_factory=list)
    coming: list[Entry] = field(default_factory=list)
    leaving: list[Entry] = field(default_factory=list)
    popular: list[Entry] = field(default_factory=list)


@dataclass(slots=True)
class GamePassData:
    """The coordinator's data."""

    views: dict[str, PlatformView]
    games: dict[str, Game]
    genres: list[str]
    currency: str | None
    updated: datetime


def _sort_key_desc(entry: Entry) -> tuple[int, float]:
    return (0, -entry.date.timestamp()) if entry.date else (1, 0.0)


def _sort_key_asc(value: datetime | None, tba: bool = False) -> tuple[int, float]:
    if value is not None:
        return (0, value.timestamp())
    return (2, 0.0) if tba else (1, 0.0)


class GamePassCoordinator(DataUpdateCoordinator[GamePassData]):
    """Coordinates the Game Pass data of one market."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Set up the coordinator from a config entry."""
        options = entry.options
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                hours=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS)
            ),
        )
        self.client = GamePassClient(
            async_get_clientsession(hass), entry.data[CONF_MARKET], entry.data[CONF_LANGUAGE]
        )
        self.locale = self.client.locale
        tier = options.get(CONF_TIER, DEFAULT_TIER)
        self.tier: str = tier if tier in TIERS else DEFAULT_TIER
        selected = options.get(CONF_PLATFORMS, DEFAULT_PLATFORMS)
        # The options flow only saves platforms of the plan; the fallback is for a plan
        # changed by hand in the stored options.
        self.platforms: list[str] = tier_platforms(self.tier, selected) or list(
            TIER_PLATFORMS[self.tier]
        )
        self.lists: dict[str, dict[str, Sigl]] = tier_lists(self.tier, self.platforms)
        self.window_weeks: int = int(options.get(CONF_WINDOW_WEEKS, DEFAULT_WINDOW_WEEKS))
        self.include_dlc: bool = options.get(CONF_INCLUDE_DLC, DEFAULT_INCLUDE_DLC)
        self.catalog_details: bool = options.get(CONF_CATALOG_DETAILS, DEFAULT_CATALOG_DETAILS)
        self.filters: dict[str, Any] = {
            "genre": FILTER_ALL,
            "platform": FILTER_ALL,
            "min_rating": 0.0,
            "cloud_only": False,
        }

        self._store: Store[dict[str, Any]] = Store(
            hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._games: dict[str, Game] = {}
        self._fetched: dict[str, datetime] = {}
        self._lists: dict[str, dict[str, list[str]]] = {}
        self._known: dict[str, dict[str, list[str]]] = {}
        self._listeners_by_platform: dict[str, EventListener] = {}
        self._pending: dict[str, list[tuple[str, list[dict[str, Any]], dict[str, Any]]]] = (
            defaultdict(list)
        )
        self._reminders: dict[tuple[str, str], Reminder] = {}
        self._unsub_precise: CALLBACK_TYPE | None = None
        self._catalog_task: asyncio.Task[None] | None = None
        self._media: dict[str, tuple[datetime, GameMedia]] = {}

    @property
    def view_platforms(self) -> list[str]:
        """The platforms that get entities: the selected ones, plus all together."""
        return [*self.platforms, PLATFORM_ALL]

    @property
    def has_cloud(self) -> bool:
        """True when the plan includes streaming from the cloud."""
        return self.tier in CLOUD_TIERS

    # --- storage --------------------------------------------------------------

    async def async_load(self) -> None:
        """Restore lists, details and the change state from the last run."""
        stored = await self._store.async_load() or {}
        for game_id, raw in (stored.get("games") or {}).items():
            try:
                self._games[game_id] = Game.from_dict(raw)
            except (TypeError, ValueError, KeyError):
                continue
        for game_id, value in (stored.get("fetched") or {}).items():
            parsed = dt_util.parse_datetime(value) if isinstance(value, str) else None
            if parsed is not None and game_id in self._games:
                self._fetched[game_id] = parsed
        self._lists = stored.get("lists") or {}
        self._known = stored.get("known") or {}
        for raw in stored.get("reminders") or []:
            try:
                reminder = Reminder.from_dict(raw)
            except (TypeError, ValueError, KeyError):
                continue
            self._reminders[(reminder.game_id, reminder.platform)] = reminder
        if stored.get("signature") != self._signature():
            # Other plan, lists, platforms, window or DLC setting: what is "known"
            # changed meaning. Learn the lists again without announcing them; lists of
            # another plan are no fallback either.
            self._known = {}
            self._lists = {}

    def _signature(self) -> list[Any]:
        return [LISTS_VERSION, self.tier, self.platforms, self.window_weeks, self.include_dlc]

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        # Reminded games keep their details, also when no list has them anymore.
        referenced: set[str] = {gid for gid, _ in self._reminders}
        for lists in self._lists.values():
            for ids in lists.values():
                referenced.update(ids)
        return {
            "signature": self._signature(),
            "lists": self._lists,
            "known": self._known,
            "reminders": [reminder.to_dict() for reminder in self._reminders.values()],
            "games": {gid: g.to_dict() for gid, g in self._games.items() if gid in referenced},
            "fetched": {
                gid: ts.isoformat() for gid, ts in self._fetched.items() if gid in referenced
            },
        }

    async def async_save(self) -> None:
        """Write the store now, for example before a reload."""
        await self._store.async_save(self._data_to_save())

    # --- events ---------------------------------------------------------------

    @callback
    def async_add_event_listener(self, platform: str, listener: EventListener) -> CALLBACK_TYPE:
        """Register the event entity of a platform; sends events that waited for it."""
        self._listeners_by_platform[platform] = listener
        for event_type, games, extra in self._pending.pop(platform, []):
            listener(event_type, games, extra)

        @callback
        def remove() -> None:
            if self._listeners_by_platform.get(platform) is listener:
                self._listeners_by_platform.pop(platform)

        return remove

    @callback
    def _emit(
        self,
        platform: str,
        event_type: str,
        entries: list[Entry],
        extra: dict[str, Any] | None = None,
    ) -> None:
        games = [self.attributes(entry) for entry in entries]
        listener = self._listeners_by_platform.get(platform)
        if listener is None:
            self._pending[platform].append((event_type, games, extra or {}))
        else:
            listener(event_type, games, extra or {})

    def attributes(self, entry: Entry) -> dict[str, Any]:
        """Attribute dictionary of an entry, for this entry's language and plan."""
        return entry.as_attribute(self.locale, self.tier)

    # --- update ---------------------------------------------------------------

    async def _async_update_data(self) -> GamePassData:
        lists, fresh = await self._async_fetch_lists()
        self._lists = lists

        priority: list[str] = []
        catalog_only: set[str] = set()
        for platform in self.platforms:
            for kind, ids in lists.get(platform, {}).items():
                # A dated view (EA Play, Ubisoft+) is built from its catalog's dates.
                if kind == LIST_CATALOG and platform not in DATED_PLATFORMS:
                    catalog_only.update(ids)
                else:
                    priority.extend(ids)
        priority = list(dict.fromkeys(priority))
        missing = [gid for gid in priority if self._needs_details(gid)]
        if missing:
            await self._async_fetch_details(missing)

        data = self._build()
        self._process_events(data, fresh)
        if self._process_reminders():
            await self.async_save()
        self._store.async_delay_save(self._data_to_save, 15)
        self._schedule_precise_refresh(data)
        # Premium and Essential find their leaving games in the catalog's dates.
        if self.catalog_details or self.tier in NARROWED_TIERS:
            self._start_catalog_task(catalog_only - set(priority))
        return data

    async def _async_fetch_lists(
        self,
    ) -> tuple[dict[str, dict[str, list[str]]], set[tuple[str, str]]]:
        requests = [
            (platform, kind, sigl)
            for platform in self.platforms
            for kind, sigl in self.lists.get(platform, {}).items()
        ]
        results = await asyncio.gather(
            *(self.client.async_get_list(sigl) for _, _, sigl in requests),
            return_exceptions=True,
        )
        lists: dict[str, dict[str, list[str]]] = defaultdict(dict)
        fresh: set[tuple[str, str]] = set()
        first_error: BaseException | None = None
        for (platform, kind, _), result in zip(requests, results, strict=True):
            if isinstance(result, GamePassMarketError):
                # Not every market has every list; that is an empty list, not an error.
                lists[platform][kind] = []
                fresh.add((platform, kind))
            elif isinstance(result, BaseException):
                first_error = first_error or result
                previous = self._lists.get(platform, {}).get(kind)
                if previous is not None:
                    lists[platform][kind] = previous
            else:
                lists[platform][kind] = result
                fresh.add((platform, kind))
        if requests and not fresh:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(first_error)},
            )
        if first_error is not None:
            _LOGGER.debug("Some Game Pass lists could not be read: %s", first_error)
        return dict(lists), fresh

    def _needs_details(self, game_id: str) -> bool:
        fetched = self._fetched.get(game_id)
        return fetched is None or dt_util.utcnow() - fetched > DETAILS_MAX_AGE

    async def _async_fetch_details(self, ids: list[str]) -> None:
        remote, mobile = await asyncio.gather(
            self.client.async_get_products(ids, HYDRATION_REMOTE),
            self.client.async_get_products(ids, HYDRATION_MOBILE),
            return_exceptions=True,
        )
        if isinstance(remote, BaseException) and isinstance(mobile, BaseException):
            _LOGGER.debug("Product details could not be read: %s", remote)
            return
        remote_data: dict[str, Any] = {} if isinstance(remote, BaseException) else remote
        mobile_data: dict[str, Any] = {} if isinstance(mobile, BaseException) else mobile
        now = dt_util.utcnow()
        for gid in ids:
            complete = gid in remote_data and gid in mobile_data
            if not complete and (
                gid in self._games or (gid not in remote_data and gid not in mobile_data)
            ):
                # Keep the older, complete copy; a half answer is tried again next time.
                continue
            game = _parse(gid, remote_data.get(gid), mobile_data.get(gid))
            if game is not None:
                self._games[gid] = game
                if complete:
                    self._fetched[gid] = now

    def _start_catalog_task(self, ids: set[str]) -> None:
        stale = sorted(gid for gid in ids if self._needs_details(gid))
        if not stale or (self._catalog_task is not None and not self._catalog_task.done()):
            return
        self._catalog_task = self.config_entry.async_create_background_task(
            self.hass, self._async_fetch_catalog(stale), name=f"{DOMAIN} catalog details"
        )

    async def _async_fetch_catalog(self, ids: list[str]) -> None:
        for start in range(0, len(ids), CATALOG_CHUNK):
            if start:
                await asyncio.sleep(1)  # a pause between the chunks, for Microsoft
            await self._async_fetch_details(ids[start : start + CATALOG_CHUNK])
        if self.data is not None:
            self.data = self._build()
            self.async_update_listeners()
        self._store.async_delay_save(self._data_to_save, 15)

    # --- precise refresh --------------------------------------------------------

    def _schedule_precise_refresh(self, data: GamePassData) -> None:
        if self._unsub_precise is not None:
            self._unsub_precise()
            self._unsub_precise = None
        now = dt_util.utcnow()
        times = [
            moment
            for view in data.views.values()
            for moment in [e.date for e in view.coming] + [e.exit for e in view.leaving]
            if moment is not None and moment > now
        ]
        if not times:
            return
        when = min(times) + PRECISE_REFRESH_DELAY
        if self.update_interval is not None and when - now >= self.update_interval:
            return
        self._unsub_precise = async_track_point_in_utc_time(
            self.hass, self._async_precise_refresh, when
        )

    async def _async_precise_refresh(self, _now: datetime) -> None:
        self._unsub_precise = None
        await self.async_request_refresh()

    async def async_shutdown(self) -> None:
        """Cancel the scheduled refresh."""
        if self._unsub_precise is not None:
            self._unsub_precise()
            self._unsub_precise = None
        await super().async_shutdown()

    # --- building the views ---------------------------------------------------

    def _ids(self, platform: str, kind: str) -> list[str]:
        return self._lists.get(platform, {}).get(kind, [])

    def _games_of(self, ids: list[str]) -> list[Game]:
        games = [self._games[gid] for gid in ids if gid in self._games]
        if self.include_dlc:
            return games
        return [g for g in games if not g.is_dlc]

    def _build(self) -> GamePassData:
        now = dt_util.utcnow()
        window_start = now - timedelta(weeks=self.window_weeks)
        views: dict[str, PlatformView] = {}
        for platform in self.platforms:
            if platform in DATED_PLATFORMS:
                views[platform] = self._build_dated(platform, now, window_start)
            else:
                views[platform] = self._build_platform(platform, now, window_start)
        views[PLATFORM_ALL] = self._build_all(views)

        catalog: set[str] = set(views[PLATFORM_ALL].catalog_ids)
        genres = sorted(
            {genre for gid in catalog if gid in self._games for genre in self._games[gid].genres},
            key=str.casefold,
        )
        currency = next((g.currency for g in self._games.values() if g.currency), None)
        return GamePassData(views, dict(self._games), genres, currency, now)

    def _build_platform(self, platform: str, now: datetime, window_start: datetime) -> PlatformView:
        tier = self.tier
        catalog = self._ids(platform, LIST_CATALOG)
        view = PlatformView(platform, catalog_ids=list(catalog))
        for game in self._games_of(self._ids(platform, LIST_NEW)):
            date = game.entry_date(platform, tier)
            if date is not None and (date < window_start or date > now):
                continue
            view.new.append(Entry(game, date=date, game_pass=[platform]))
        view.new.sort(key=_sort_key_desc)

        for game in self._games_of(self._ids(platform, LIST_COMING)):
            date = game.entry_date(platform, tier)
            if date is not None and date < now - COMING_GRACE:
                continue
            view.coming.append(
                Entry(
                    game,
                    date=date,
                    tba=date is None and game.entry_tba(platform, tier),
                    day_one=game.is_day_one(platform, tier),
                    game_pass=[platform],
                )
            )
        view.coming.sort(key=lambda e: _sort_key_asc(e.date, e.tba))

        narrowed = tier in NARROWED_TIERS
        in_catalog = set(catalog)
        leaving: dict[str, Entry] = {}
        for game in self._games_of(self._ids(platform, LIST_LEAVING)):
            if narrowed and game.id not in in_catalog:
                continue
            exit_date = game.exit_date(platform, tier)
            if exit_date is None and narrowed:
                # Leaves Ultimate, and with it every plan.
                exit_date = game.exit_date(platform)
            if exit_date is not None and exit_date < now:
                continue
            leaving[game.id] = Entry(
                game, date=game.entry_date(platform, tier), exit=exit_date, game_pass=[platform]
            )
        if narrowed:
            # Games that leave the plan but stay in Ultimate are in no list.
            for game in self._games_of(catalog):
                exit_date = game.exit_date(platform, tier)
                if game.id in leaving or exit_date is None:
                    continue
                if now <= exit_date <= now + LEAVING_HORIZON:
                    leaving[game.id] = Entry(
                        game,
                        date=game.entry_date(platform, tier),
                        exit=exit_date,
                        game_pass=[platform],
                    )
        view.leaving = sorted(leaving.values(), key=lambda e: _sort_key_asc(e.exit))

        for game in self._games_of(self._ids(platform, LIST_POPULAR)):
            if narrowed and game.id not in in_catalog:
                continue
            view.popular.append(
                Entry(game, date=game.entry_date(platform, tier), game_pass=[platform])
            )
        return view

    def _build_dated(self, platform: str, now: datetime, window_start: datetime) -> PlatformView:
        """A view of EA Play or Ubisoft+ Classics, from the dates of its catalog."""
        tier = self.tier
        view = PlatformView(platform, catalog_ids=list(self._ids(platform, LIST_CATALOG)))
        for game in self._games_of(view.catalog_ids):
            date = game.entry_date(platform, tier)
            exit_date = game.exit_date(platform, tier)
            if date is not None and window_start <= date <= now:
                view.new.append(Entry(game, date=date, game_pass=[platform]))
            elif (date is not None and date > now) or (
                date is None and game.entry_tba(platform, tier)
            ):
                view.coming.append(
                    Entry(
                        game,
                        date=date,
                        tba=date is None,
                        day_one=game.is_day_one(platform, tier),
                        game_pass=[platform],
                    )
                )
            if exit_date is not None and now <= exit_date <= now + LEAVING_HORIZON:
                view.leaving.append(Entry(game, date=date, exit=exit_date, game_pass=[platform]))
        view.new.sort(key=_sort_key_desc)
        view.coming.sort(key=lambda e: _sort_key_asc(e.date, e.tba))
        view.leaving.sort(key=lambda e: _sort_key_asc(e.exit))
        return view

    def _build_all(self, views: dict[str, PlatformView]) -> PlatformView:
        merged = PlatformView(PLATFORM_ALL)
        catalog: dict[str, None] = {}
        for view in views.values():
            catalog.update(dict.fromkeys(view.catalog_ids))
        merged.catalog_ids = list(catalog)

        def merge(attr: str, pick: Callable[[list[datetime]], datetime]) -> list[Entry]:
            by_id: dict[str, Entry] = {}
            for view in views.values():
                for entry in getattr(view, attr):
                    current = by_id.get(entry.game.id)
                    if current is None:
                        by_id[entry.game.id] = Entry(
                            entry.game,
                            date=entry.date,
                            exit=entry.exit,
                            tba=entry.tba,
                            day_one=entry.day_one,
                            game_pass=list(entry.game_pass),
                        )
                        continue
                    current.game_pass.extend(
                        p for p in entry.game_pass if p not in current.game_pass
                    )
                    dates = [d for d in (current.date, entry.date) if d is not None]
                    current.date = pick(dates) if dates else None
                    exits = [d for d in (current.exit, entry.exit) if d is not None]
                    current.exit = min(exits) if exits else None
                    current.tba = current.tba and entry.tba
                    current.day_one = current.day_one or entry.day_one
            return list(by_id.values())

        merged.new = sorted(merge("new", max), key=_sort_key_desc)
        merged.coming = sorted(merge("coming", min), key=lambda e: _sort_key_asc(e.date, e.tba))
        merged.leaving = sorted(merge("leaving", min), key=lambda e: _sort_key_asc(e.exit))
        return merged

    # --- change detection -----------------------------------------------------

    def _raw_ids(self, platform: str, kind: str) -> set[str]:
        """All ids of the lists behind one view list, with or without details."""
        if platform == PLATFORM_ALL:
            return {gid for p in self.platforms for gid in self._raw_ids(p, kind)}
        if platform in DATED_PLATFORMS:
            return set(self._ids(platform, LIST_CATALOG))
        ids = set(self._ids(platform, kind))
        if kind == LIST_LEAVING and self.tier in NARROWED_TIERS:
            # Found from the dates of the catalog too; while their details are still
            # loading, its games must not count as new departures later.
            ids |= set(self._ids(platform, LIST_CATALOG))
        return ids

    def _is_fresh(self, platform: str, kind: str, fresh: set[tuple[str, str]]) -> bool:
        if platform == PLATFORM_ALL:
            return all(self._is_fresh(p, kind, fresh) for p in self.platforms)
        if platform in DATED_PLATFORMS:
            return (platform, LIST_CATALOG) in fresh
        if kind == LIST_LEAVING and self.tier in NARROWED_TIERS:
            return (platform, kind) in fresh and (platform, LIST_CATALOG) in fresh
        return (platform, kind) in fresh

    @callback
    def _process_events(self, data: GamePassData, fresh: set[tuple[str, str]]) -> None:
        now = dt_util.utcnow()
        for platform, view in data.views.items():
            for kind, event_type, entries in (
                (LIST_NEW, EVENT_ADDED, view.new),
                (LIST_COMING, EVENT_ANNOUNCED, view.coming),
                (LIST_LEAVING, EVENT_LEAVING, view.leaving),
            ):
                if not self._is_fresh(platform, kind, fresh):
                    continue
                current = [e.game.id for e in entries]
                raw = self._raw_ids(platform, kind)
                known = self._known.setdefault(platform, {}).get(kind)
                if known is None:
                    # First run for this list: remember it, announce nothing. Games
                    # without details yet count as known, so they stay quiet later.
                    self._known[platform][kind] = sorted(set(current) | raw)
                    continue
                known_ids = set(known)
                # A known game whose details are missing right now stays known.
                waiting = [gid for gid in known if gid in raw and gid not in self._games]
                self._known[platform][kind] = current + [g for g in waiting if g not in current]
                changed = [e for e in entries if e.game.id not in known_ids]
                if event_type == EVENT_ADDED:
                    changed = [
                        e for e in changed if e.date is None or e.date >= now - ADDED_EVENT_MAX_AGE
                    ]
                if changed:
                    self._emit(platform, event_type, changed)

    # --- reminders ------------------------------------------------------------

    @property
    def reminders(self) -> list[Reminder]:
        """The reminders that have not fired yet, oldest first."""
        return list(self._reminders.values())

    def reminded_platforms(self, game_id: str) -> list[str]:
        """The platforms with a reminder for a game, in display order."""
        return [p for p in SOURCE_PLATFORMS if (game_id, p) in self._reminders]

    def is_coming(self, game_id: str, platform: str) -> bool:
        """True when the game is announced for the platform and not there yet."""
        if self.data is None or platform not in self.platforms:
            return False
        view = self.data.views.get(platform)
        return view is not None and any(e.game.id == game_id for e in view.coming)

    async def async_set_reminder(self, game_id: str, platform: str, enabled: bool) -> list[str]:
        """Add or remove the reminder of a game on one platform.

        A reminder fires once, when the game arrives on that platform, and is then
        gone. It can only be set for a game that is announced for the platform.
        """
        key = (game_id, platform)
        if enabled:
            if key in self._reminders:
                return self.reminded_platforms(game_id)
            if platform not in self.platforms:
                raise ReminderError("unknown_platform")
            game = self._games.get(game_id)
            if game is None:
                raise ReminderError("unknown_game")
            if not self.is_coming(game_id, platform):
                raise ReminderError("not_coming")
            self._reminders[key] = Reminder(
                game_id=game_id,
                platform=platform,
                title=game.title,
                image=image_url(game.tile, 300),
                url=game.store_url(self.locale),
                created=dt_util.utcnow(),
            )
        elif self._reminders.pop(key, None) is None:
            return self.reminded_platforms(game_id)
        await self.async_save()
        self.async_update_listeners()
        return self.reminded_platforms(game_id)

    def _has_arrived(self, game_id: str, platform: str, now: datetime) -> bool:
        """True when a game is playable with the pass of a platform.

        On console and PC a game in the "recently added" list has arrived. One in the
        catalog has arrived unless its date is still ahead: Microsoft lists announced
        games separately, but a game listed early must not be reported early. EA Play
        and Ubisoft+ Classics have only a catalog, which also holds announced games;
        there the date decides.
        """
        game = self._games.get(game_id)
        if game is None:
            return False
        date = game.entry_date(platform, self.tier)
        if platform in DATED_PLATFORMS:
            if game_id not in self._ids(platform, LIST_CATALOG):
                return False
            if date is not None:
                return date <= now
            return not game.entry_tba(platform, self.tier)
        if game_id in self._ids(platform, LIST_NEW):
            return True
        return game_id in self._ids(platform, LIST_CATALOG) and (date is None or date <= now)

    @callback
    def _process_reminders(self) -> bool:
        """Fire the reminders of games that arrived; True when any fired."""
        now = dt_util.utcnow()
        due: dict[str, list[Reminder]] = defaultdict(list)
        for reminder in self._reminders.values():
            if reminder.platform not in self.platforms:
                continue
            if reminder.game_id not in self._games:
                continue  # details come with the next check
            if self._has_arrived(reminder.game_id, reminder.platform, now):
                due[reminder.platform].append(reminder)
        for platform, reminders in due.items():
            entries = []
            for reminder in reminders:
                game = self._games[reminder.game_id]
                entries.append(
                    Entry(
                        game,
                        date=game.entry_date(platform, self.tier) or now,
                        game_pass=[platform],
                    )
                )
                del self._reminders[(reminder.game_id, platform)]
            # On the platform's entity and on the one of all platforms, like other
            # news: an automation may listen to either of them.
            extra = {"reminder_platform": platform}
            self._emit(platform, EVENT_REMINDER, entries, extra)
            self._emit(PLATFORM_ALL, EVENT_REMINDER, entries, extra)
        return bool(due)

    # --- recommendations ------------------------------------------------------

    def recommendations(self) -> tuple[int, list[Entry]]:
        """Catalog games that match the filter entities, best rated first."""
        data = self.data
        if data is None:
            return 0, []
        platform = self.filters.get("platform", FILTER_ALL)
        genre = self.filters.get("genre", FILTER_ALL)
        min_rating = float(self.filters.get("min_rating") or 0)
        cloud_only = bool(self.filters.get("cloud_only")) and self.has_cloud
        if platform != FILTER_ALL and platform in data.views:
            platforms = [platform]
        else:
            platforms = list(self.platforms)
        matches: dict[str, Entry] = {}
        for plat in platforms:
            for game in self._games_of(data.views[plat].catalog_ids):
                if genre != FILTER_ALL and genre not in game.genres:
                    continue
                if min_rating > 0 and (game.rating is None or game.rating < min_rating):
                    continue
                if cloud_only and not game.has_cloud(self.tier):
                    continue
                entry = matches.get(game.id)
                if entry is None:
                    matches[game.id] = Entry(
                        game, date=game.entry_date(plat, self.tier), game_pass=[plat]
                    )
                elif plat not in entry.game_pass:
                    entry.game_pass.append(plat)
        ordered = sorted(
            matches.values(),
            key=lambda e: (
                -(e.game.rating or 0),
                -(e.game.rating_count or 0),
                e.game.title.casefold(),
            ),
        )
        return len(ordered), ordered[:RECOMMENDATIONS_LIMIT]

    # --- details of one game -------------------------------------------------

    def has_game(self, game_id: str) -> bool:
        """True when this entry knows the game."""
        return game_id in self._games

    async def async_game_details(self, game_id: str) -> dict[str, Any] | None:
        """Full description, screenshots and trailers of a known game.

        Fetched when a dashboard opens the game and kept in memory for a day, so the
        store and the entity attributes stay small. Without an answer from Microsoft
        the known details are returned, with "complete" set to False.
        """
        game = self._games.get(game_id)
        if game is None:
            return None
        now = dt_util.utcnow()
        cached = self._media.get(game_id)
        media = cached[1] if cached and now - cached[0] < DETAILS_MAX_AGE else None
        if media is None:
            try:
                products = await self.client.async_get_products([game_id], HYDRATION_REMOTE)
            except GamePassError as err:
                _LOGGER.debug("Details of %s could not be fetched: %s", game_id, err)
                products = {}
            if remote := products.get(game_id):
                media = parse_media(remote)
                self._media.pop(game_id, None)
                self._media[game_id] = (now, media)
                while len(self._media) > MEDIA_CACHE_SIZE:
                    self._media.pop(next(iter(self._media)))
        return {
            "id": game.id,
            "title": game.title,
            "description": (media.description if media else None) or game.description,
            "developer": game.developer,
            "publisher": game.publisher,
            "screenshots": media.screenshots if media else [],
            "trailers": media.trailers if media else [],
            "hero": image_url(game.hero, 1920),
            "url": game.store_url(self.locale),
            "complete": media is not None,
        }

    def diagnostics(self) -> dict[str, Any]:
        """Counts for the diagnostics download."""
        return {
            "locale": self.locale,
            "tier": self.tier,
            "platforms": self.platforms,
            "list_ids": {
                p: {k: sigl.key for k, sigl in kinds.items()} for p, kinds in self.lists.items()
            },
            "lists": {p: {k: len(v) for k, v in lists.items()} for p, lists in self._lists.items()},
            "games_with_details": len(self._games),
            "known": {p: {k: len(v) for k, v in kinds.items()} for p, kinds in self._known.items()},
            "reminders": len(self._reminders),
            "filters": self.filters,
        }


def _parse(
    game_id: str, remote: dict[str, Any] | None, mobile: dict[str, Any] | None
) -> Game | None:
    try:
        return parse_game(game_id, remote, mobile)
    except (TypeError, ValueError, AttributeError) as err:
        _LOGGER.debug("Product %s could not be parsed: %s", game_id, err)
        return None
