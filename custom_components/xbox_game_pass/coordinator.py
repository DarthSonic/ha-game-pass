"""Fetches the Game Pass lists, keeps product details and detects changes."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import probatio
from homeassistant.components.media_player import (
    ATTR_MEDIA_CONTENT_ID,
    ATTR_MEDIA_CONTENT_TYPE,
    SERVICE_BROWSE_MEDIA,
    BrowseMedia,
)
from homeassistant.components.media_player import DOMAIN as MEDIA_PLAYER_DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import (
    async_track_point_in_utc_time,
    async_track_time_interval,
)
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
    DEFAULT_WATCH_DAYS,
    DEFAULT_WATCH_INSTALLED,
    DEFAULT_WINDOW_WEEKS,
    DETAILS_MAX_AGE,
    DOMAIN,
    EVENT_ADDED,
    EVENT_ANNOUNCED,
    EVENT_LEAVING,
    EVENT_REMINDER,
    EVENT_WATCHLIST,
    FILTER_ALL,
    INSTALLED_SYNC_INTERVAL,
    LIST_CATALOG,
    LIST_COMING,
    LIST_LEAVING,
    LIST_NEW,
    LIST_POPULAR,
    MAX_WATCH_DAYS,
    PLATFORM_ALL,
    PLATFORM_CONSOLE,
    PLATFORM_PC,
    PRECISE_REFRESH_DELAY,
    SOURCE_PLATFORMS,
    STAGE_ANNOUNCED,
    STAGE_FINAL,
    TIER_ULTIMATE,
    TIERS,
    XBOX_DOMAIN,
    XBOX_GAMES_FOLDER,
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
from .watchlist import (
    SOURCE_INSTALLED,
    SOURCE_MANUAL,
    STATUS_AVAILABLE,
    STATUS_COMING,
    STATUS_GONE,
    STATUS_LEAVING,
    WatchItem,
    find_game,
    from_reminders,
    to_reminders,
)

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
# Without a list of leaving games, an exit date this close counts as leaving.
LEAVING_HORIZON = timedelta(days=45)
# A coming game stays "coming" for a short while after its date, until Microsoft
# moves it to the "recently added" list.
COMING_GRACE = timedelta(hours=12)
CATALOG_CHUNK = 200
# Games of the recommendations in the sensor: the first page of the dashboard.
RECOMMENDATIONS_LIMIT = 20
# The recommendations rank games by their rating drawn towards the mean of the catalog, as
# strongly as this many ratings (a Bayesian average): five stars from two ratings then
# count for little, 4.8 from four million for nearly all.
RATING_PRIOR = 100
# A recommendation has at least this weighted rating, and there are at most this many: in
# a German catalog of about 900 games 301 reach 4.0, so without a genre the 100 best stand,
# within a genre the floor (69 shooters, 6 sports games).
RECOMMENDATION_FLOOR = 4.0
RECOMMENDATIONS_MAX = 100
# Details of opened games kept in memory (full description, screenshots, trailers).
MEDIA_CACHE_SIZE = 100

type EventListener = Callable[[str, list[dict[str, Any]], dict[str, Any]], None]


class ReminderError(Exception):
    """A game cannot be put on the watchlist or reminded of; the code says why."""

    def __init__(self, code: str) -> None:
        """Remember the code."""
        super().__init__(code)
        self.code = code


@dataclass(slots=True)
class WatchState:
    """Where a watched game stands on the platforms it is followed on."""

    status: str
    # The game as an entry, for its attributes; None while its details are unknown.
    entry: Entry | None = None

    @property
    def due(self) -> datetime | None:
        """Its arrival while coming, its departure while leaving."""
        if self.entry is None:
            return None
        if self.status == STATUS_COMING:
            return self.entry.date
        if self.status == STATUS_LEAVING:
            return self.entry.exit
        return None


def _exit_key(entry: Entry) -> str:
    """What a reported departure is remembered by: its date, if Microsoft gave one."""
    return entry.exit.isoformat() if entry.exit else "soon"


def _browsed_ids(result: Any) -> set[str] | None:
    """The content ids in one console's answer to media_player.browse_media.

    Inside Home Assistant the answer is a BrowseMedia object; only the way out to the
    frontend or the REST API turns it into a dict. Both are read.
    """
    if isinstance(result, BrowseMedia):
        return {str(c.media_content_id) for c in result.children or [] if c.media_content_id}
    if isinstance(result, dict):
        return {
            str(c["media_content_id"])
            for c in result.get("children") or []
            if isinstance(c, dict) and c.get("media_content_id")
        }
    return None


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
        self._watch: dict[str, WatchItem] = {}
        # Installed games someone took off the list: not added again while installed.
        self._dismissed: set[str] = set()
        self.watch_days: int = DEFAULT_WATCH_DAYS
        self.watch_installed: bool = DEFAULT_WATCH_INSTALLED
        # The last answer of the consoles: installed games, and when they were read.
        self.installed_ids: set[str] | None = None
        self.installed_checked: datetime | None = None
        self.consoles: int = 0
        self._installed_lock = asyncio.Lock()
        self._unsub_installed: CALLBACK_TYPE | None = None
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
        if "watchlist" in stored:
            for raw in stored.get("watchlist") or []:
                try:
                    item = WatchItem.from_dict(raw)
                except (TypeError, ValueError, KeyError):
                    continue
                self._watch[item.game_id] = item
        else:
            # Up to 0.3 there were only the reminders for arrivals; each game becomes
            # an entry of the watchlist that keeps them.
            self._watch = from_reminders(stored.get("reminders") or [])
        self._dismissed = {str(gid) for gid in stored.get("dismissed") or []}
        settings = stored.get("watch_settings") or {}
        days = settings.get("days", DEFAULT_WATCH_DAYS)
        if isinstance(days, int) and not isinstance(days, bool):
            self.watch_days = min(max(days, 0), MAX_WATCH_DAYS)
        installed = settings.get("installed", DEFAULT_WATCH_INSTALLED)
        self.watch_installed = installed if isinstance(installed, bool) else DEFAULT_WATCH_INSTALLED
        # The watchlist stays as it is when the lists are learned again below.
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
        # Watched games keep their details, also when no list has them anymore.
        referenced: set[str] = set(self._watch)
        for lists in self._lists.values():
            for ids in lists.values():
                referenced.update(ids)
        return {
            "signature": self._signature(),
            "lists": self._lists,
            "known": self._known,
            "watchlist": [item.to_dict() for item in self._watch.values()],
            "dismissed": sorted(self._dismissed),
            "watch_settings": {"days": self.watch_days, "installed": self.watch_installed},
            # The waiting arrival reminders as 0.3 stored them, kept after a downgrade.
            "reminders": to_reminders(self._watch.values()),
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
        # Watched games need fresh dates: a departure is found in them.
        priority.extend(self._watch)
        priority = list(dict.fromkeys(priority))
        missing = [gid for gid in priority if self._needs_details(gid)]
        if missing:
            await self._async_fetch_details(missing)

        data = self._build()
        self._process_events(data, fresh)
        reminded = self._process_reminders()
        if self._process_watchlist(data) or reminded:
            await self.async_save()
        self._store.async_delay_save(self._data_to_save, 15)
        self._schedule_precise_refresh(data)
        # Premium and Essential find their leaving games in the catalog's dates.
        if self.loads_catalog:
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

    @property
    def loads_catalog(self) -> bool:
        """True when the details of the whole catalog are loaded, not only of the lists."""
        return self.catalog_details or self.tier in NARROWED_TIERS

    @property
    def catalog_loading(self) -> bool:
        """True while the details of the catalog are loaded in the background."""
        return self._catalog_task is not None and not self._catalog_task.done()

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
        # The last call for a watched game that leaves comes on its day, too.
        times.extend(t for t in self._final_times(data) if t > now)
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
        """Cancel the scheduled refresh and the reading of installed games."""
        if self._unsub_precise is not None:
            self._unsub_precise()
            self._unsub_precise = None
        self._stop_installed_sync()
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

    # --- watchlist ------------------------------------------------------------

    @property
    def watchlist(self) -> list[WatchItem]:
        """The watched games, in the order they were added."""
        return list(self._watch.values())

    def watch_item(self, game_id: str) -> WatchItem | None:
        """The watchlist entry of a game, if it is on the list."""
        return self._watch.get(game_id)

    def reminded_platforms(self, game_id: str) -> list[str]:
        """The platforms with a waiting reminder for a game's arrival, in display order."""
        item = self._watch.get(game_id)
        return list(item.arrival) if item else []

    def is_coming(self, game_id: str, platform: str) -> bool:
        """True when the game is announced for the platform and not there yet."""
        if self.data is None or platform not in self.platforms:
            return False
        view = self.data.views.get(platform)
        return view is not None and any(e.game.id == game_id for e in view.coming)

    @property
    def can_watch_installed(self) -> bool:
        """Installed games are read from consoles, so this needs the console catalog."""
        return PLATFORM_CONSOLE in self.platforms

    def watch_platforms(self, item: WatchItem) -> list[str]:
        """The chosen platforms a watched game is followed on."""
        if item.platforms:
            return [p for p in self.platforms if p in item.platforms]
        return list(self.platforms)

    def watch_state(self, item: WatchItem, data: GamePassData | None = None) -> WatchState:
        """Whether a watched game is coming, there, leaving or gone, and since when."""
        return self.game_state(item.game_id, self.watch_platforms(item), data)

    def game_state(
        self, game_id: str, platforms: list[str] | None = None, data: GamePassData | None = None
    ) -> WatchState:
        """Whether a game is coming, there, leaving or gone on the platforms (all chosen ones)."""
        data = data or self.data
        game = self._games.get(game_id)
        if data is None:
            return WatchState(STATUS_GONE)
        now = dt_util.utcnow()
        coming: list[Entry] = []
        leaving: list[Entry] = []
        present: list[str] = []
        for platform in self.platforms if platforms is None else platforms:
            view = data.views.get(platform)
            if view is None:
                continue
            found_coming = next((e for e in view.coming if e.game.id == game_id), None)
            found_leaving = next((e for e in view.leaving if e.game.id == game_id), None)
            # Listed ahead of its date it is not there yet; without details it counts.
            listed = (
                game_id in view.catalog_ids or any(e.game.id == game_id for e in view.new)
            ) and (game is None or self.has_arrived(game_id, platform, now))
            if found_leaving is not None:
                leaving.append(found_leaving)
            if found_coming is not None:
                coming.append(found_coming)
            elif listed:
                present.append(platform)
        game_pass = [
            p
            for p in SOURCE_PLATFORMS
            if p in present
            or any(p in e.game_pass for e in coming)
            or any(p in e.game_pass for e in leaving)
        ]
        if leaving:
            exits = [e.exit for e in leaving if e.exit is not None]
            status = STATUS_LEAVING
            date = None
            exit_date = min(exits) if exits else None
        elif present:
            status, date, exit_date = STATUS_AVAILABLE, None, None
        elif coming:
            dates = [e.date for e in coming if e.date is not None]
            status, date, exit_date = STATUS_COMING, (min(dates) if dates else None), None
        else:
            return WatchState(STATUS_GONE, Entry(game, game_pass=[]) if game else None)
        if game is None:
            return WatchState(status)
        entry = Entry(
            game,
            date=date if status == STATUS_COMING else game.entry_date(game_pass[0], self.tier),
            exit=exit_date,
            tba=status == STATUS_COMING and date is None and all(e.tba for e in coming),
            day_one=any(e.day_one for e in coming),
            game_pass=game_pass,
        )
        return WatchState(status, entry)

    def sorted_watchlist(self) -> list[tuple[WatchItem, WatchState]]:
        """The watched games with their state: open ones first, the next date first.

        Leaving games come first, then coming and available ones, then the games no
        longer in Game Pass; ticked-off games come last.
        """
        rank = {STATUS_LEAVING: 0, STATUS_COMING: 1, STATUS_AVAILABLE: 2, STATUS_GONE: 3}
        pairs = [(item, self.watch_state(item)) for item in self._watch.values()]

        def key(pair: tuple[WatchItem, WatchState]) -> tuple[bool, int, float, str]:
            item, state = pair
            due = state.due
            return (
                item.completed is not None,
                rank[state.status],
                due.timestamp() if due else float("inf"),
                item.title.casefold(),
            )

        return sorted(pairs, key=key)

    def watch_attributes(self, item: WatchItem, state: WatchState) -> dict[str, Any]:
        """A watched game for the dashboard: its attributes and how it is watched."""
        if state.entry is not None:
            data = self.attributes(state.entry)
        else:
            data = {
                "id": item.game_id,
                "title": item.title,
                "image": item.image,
                "url": item.url,
                "date": None,
                "game_pass": [],
            }
        if state.status == STATUS_GONE:
            data["not_coming"] = True
        data.update(
            {
                "watch": state.status,
                "reminders": list(item.arrival),
                "source": item.source,
                "completed": item.completed is not None,
            }
        )
        return data

    def _new_item(self, game: Game, source: str) -> WatchItem:
        return WatchItem(
            game_id=game.id,
            title=game.title,
            image=image_url(game.tile, 300),
            url=game.store_url(self.locale),
            created=dt_util.utcnow(),
            source=source,
        )

    def _leaving_entries(self, data: GamePassData, item: WatchItem) -> dict[str, Entry]:
        """The departures of a watched game, by platform."""
        result: dict[str, Entry] = {}
        for platform in self.watch_platforms(item):
            view = data.views.get(platform)
            entry = (
                next((e for e in view.leaving if e.game.id == item.game_id), None) if view else None
            )
            if entry is not None:
                result[platform] = entry
        return result

    def _mark_known_departures(self, item: WatchItem) -> None:
        if self.data is None:
            return
        now = dt_util.utcnow()
        window = timedelta(days=self.watch_days)
        for platform, entry in self._leaving_entries(self.data, item).items():
            key = _exit_key(entry)
            item.announced[platform] = key
            if self.watch_days > 0 and entry.exit is not None and entry.exit - now <= window:
                item.final[platform] = key

    async def _async_watch_changed(self) -> None:
        await self.async_save()
        self.async_update_listeners()

    async def async_set_watch(self, game_id: str, enabled: bool) -> WatchItem | None:
        """Put a game on the watchlist or take it off.

        The dashboard shows a departure that is already known, so a game put on the list
        while it leaves gets no message about it until the last call; one within the
        last days gets none. A new date is reported again.
        """
        item = self._watch.get(game_id)
        if enabled:
            if item is not None:
                if item.source == SOURCE_MANUAL:
                    return item
                item.source = SOURCE_MANUAL
            else:
                game = self._games.get(game_id)
                if game is None:
                    raise ReminderError("unknown_game")
                item = self._watch[game_id] = self._new_item(game, SOURCE_MANUAL)
                self._mark_known_departures(item)
            self._dismissed.discard(game_id)
        else:
            if item is None:
                return None
            self._remove_items([game_id])
            item = None
        await self._async_watch_changed()
        return item

    def known_games(self) -> list[Game]:
        """The games of the chosen catalogs, also the announced and leaving ones."""
        return [
            self._games[gid]
            for gid in dict.fromkeys(
                gid
                for platform in self.platforms
                for kind in (LIST_CATALOG, LIST_NEW, LIST_COMING, LIST_LEAVING)
                for gid in self._ids(platform, kind)
            )
            if gid in self._games
        ]

    async def async_add_watch_by_title(self, title: str) -> WatchItem:
        """Put the game of this title on the watchlist (from the to-do list or Assist)."""
        game = find_game(title, self.known_games())
        item = await self.async_set_watch(game.id, True) if game is not None else None
        if item is None:
            raise ReminderError("no_match")
        return item

    async def async_complete_watch(self, game_id: str, completed: bool) -> None:
        """Tick a watched game off, or take it up again; ticked-off games get no reminders."""
        item = self._watch.get(game_id)
        if item is None:
            raise ReminderError("unknown_game")
        if (item.completed is not None) == completed:
            return
        item.completed = dt_util.utcnow() if completed else None
        if completed:
            item.arrival = []
        await self._async_watch_changed()

    async def async_remove_watch(self, game_ids: list[str]) -> None:
        """Take games off the watchlist."""
        if self._remove_items(game_ids):
            await self._async_watch_changed()

    def _remove_items(self, game_ids: list[str]) -> bool:
        removed = False
        for game_id in game_ids:
            if self._watch.pop(game_id, None) is None:
                continue
            removed = True
            if self.watch_installed and game_id in (self.installed_ids or set()):
                # Otherwise the next look at the consoles would put it back.
                self._dismissed.add(game_id)
        return removed

    async def async_set_reminder(self, game_id: str, platform: str, enabled: bool) -> list[str]:
        """Add or remove the reminder of a game's arrival on one platform.

        A reminder puts the game on the watchlist. It fires once, when the game arrives
        on that platform; the game stays on the list. It can only be set for a game that
        is announced for the platform.
        """
        item = self._watch.get(game_id)
        if enabled:
            if item is not None and platform in item.arrival:
                return list(item.arrival)
            if platform not in self.platforms:
                raise ReminderError("unknown_platform")
            game = self._games.get(game_id)
            if game is None:
                raise ReminderError("unknown_game")
            if not self.is_coming(game_id, platform):
                raise ReminderError("not_coming")
            if item is None:
                item = self._watch[game_id] = self._new_item(game, SOURCE_MANUAL)
                self._dismissed.discard(game_id)
            item.source = SOURCE_MANUAL
            item.completed = None
            item.arrival = [p for p in SOURCE_PLATFORMS if p in (*item.arrival, platform)]
        else:
            if item is None or platform not in item.arrival:
                return self.reminded_platforms(game_id)
            item.arrival = [p for p in item.arrival if p != platform]
        await self._async_watch_changed()
        return list(item.arrival)

    async def async_set_watch_days(self, days: int) -> None:
        """Set how many days before a departure the last call comes; 0 sends none."""
        self.watch_days = min(max(int(days), 0), MAX_WATCH_DAYS)
        if self.data is not None:
            # A longer lead time may make a last call due right now.
            self._process_watchlist(self.data)
            self._schedule_precise_refresh(self.data)
        await self._async_watch_changed()

    def has_arrived(self, game_id: str, platform: str, now: datetime) -> bool:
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
    def _emit_personal(
        self,
        event_type: str,
        by_platform: dict[str, list[Entry]],
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Send news of picked games on each platform's entity, and once on all platforms'.

        On the entity of all platforms a game that is due on several platforms at once
        comes once, with all of them.
        """
        platforms = [p for p in SOURCE_PLATFORMS if by_platform.get(p)]
        if not platforms:
            return
        merged: dict[str, Entry] = {}
        for platform in platforms:
            entries = by_platform[platform]
            self._emit(
                platform, event_type, entries, {**(extra or {}), "reminder_platform": platform}
            )
            for entry in entries:
                current = merged.get(entry.game.id)
                if current is None:
                    merged[entry.game.id] = Entry(
                        entry.game,
                        date=entry.date,
                        exit=entry.exit,
                        game_pass=list(entry.game_pass),
                    )
                    continue
                current.game_pass.extend(p for p in entry.game_pass if p not in current.game_pass)
                exits = [d for d in (current.exit, entry.exit) if d is not None]
                current.exit = min(exits) if exits else None
        all_extra: dict[str, Any] = {**(extra or {}), "reminder_platforms": platforms}
        if len(platforms) == 1:
            all_extra["reminder_platform"] = platforms[0]
        self._emit(PLATFORM_ALL, event_type, list(merged.values()), all_extra)

    @callback
    def _process_reminders(self) -> bool:
        """Fire the reminders of games that arrived; True when any fired."""
        now = dt_util.utcnow()
        due: dict[str, list[Entry]] = defaultdict(list)
        for item in self._watch.values():
            game = self._games.get(item.game_id)
            if game is None or item.completed is not None:
                continue  # details come with the next check
            for platform in list(item.arrival):
                if platform not in self.platforms:
                    continue
                if self.has_arrived(item.game_id, platform, now):
                    due[platform].append(
                        Entry(
                            game,
                            date=game.entry_date(platform, self.tier) or now,
                            game_pass=[platform],
                        )
                    )
                    item.arrival.remove(platform)
        self._emit_personal(EVENT_REMINDER, due)
        return bool(due)

    @callback
    def _process_watchlist(self, data: GamePassData) -> bool:
        """Report watched games that leave: when Microsoft says so, and shortly before.

        Each departure is reported once per platform and date; when the date moves, it
        is reported again. One announced within the last days gets only the last call.
        """
        now = dt_util.utcnow()
        window = timedelta(days=self.watch_days)
        due: dict[str, dict[str, list[Entry]]] = {
            STAGE_ANNOUNCED: defaultdict(list),
            STAGE_FINAL: defaultdict(list),
        }
        for item in self._watch.values():
            if item.completed is not None:
                continue
            for platform, entry in self._leaving_entries(data, item).items():
                key = _exit_key(entry)
                last_call = (
                    self.watch_days > 0 and entry.exit is not None and entry.exit - now <= window
                )
                if last_call and item.final.get(platform) != key:
                    stage = STAGE_FINAL
                    item.final[platform] = key
                elif item.announced.get(platform) != key:
                    stage = STAGE_ANNOUNCED
                else:
                    continue
                item.announced[platform] = key
                due[stage][platform].append(
                    Entry(entry.game, date=entry.date, exit=entry.exit, game_pass=[platform])
                )
        for stage, by_platform in due.items():
            self._emit_personal(EVENT_WATCHLIST, by_platform, {"stage": stage})
        return any(due.values())

    def _final_times(self, data: GamePassData) -> list[datetime]:
        """When the last calls of watched games become due."""
        if self.watch_days <= 0:
            return []
        window = timedelta(days=self.watch_days)
        return [
            entry.exit - window
            for item in self._watch.values()
            if item.completed is None
            for entry in self._leaving_entries(data, item).values()
            if entry.exit is not None
        ]

    # --- installed games ------------------------------------------------------

    @callback
    def async_start_installed_sync(self) -> None:
        """Read the installed games now and then, while that is switched on."""
        self._stop_installed_sync()
        if not (self.watch_installed and self.can_watch_installed):
            return
        self._unsub_installed = async_track_time_interval(
            self.hass,
            self.async_sync_installed,
            INSTALLED_SYNC_INTERVAL,
            name=f"{DOMAIN} installed games",
            cancel_on_shutdown=True,
        )
        self.config_entry.async_create_background_task(
            self.hass, self.async_sync_installed(), name=f"{DOMAIN} installed games"
        )

    @callback
    def _stop_installed_sync(self) -> None:
        if self._unsub_installed is not None:
            self._unsub_installed()
            self._unsub_installed = None

    async def async_set_watch_installed(self, enabled: bool) -> None:
        """Switch the filling of the watchlist from the consoles on or off.

        Switched off, the games it put there leave the list again.
        """
        self.watch_installed = enabled
        if not enabled:
            for game_id in [g for g, i in self._watch.items() if i.source == SOURCE_INSTALLED]:
                del self._watch[game_id]
            self._dismissed.clear()
            self.installed_ids = None
            self.installed_checked = None
        await self._async_watch_changed()
        self.async_start_installed_sync()

    def _xbox_players(self) -> list[str]:
        """The consoles of the Xbox integration."""
        registry = er.async_get(self.hass)
        return sorted(
            entry.entity_id
            for entry in registry.entities.values()
            if entry.platform == XBOX_DOMAIN
            and entry.domain == MEDIA_PLAYER_DOMAIN
            and entry.disabled_by is None
        )

    async def async_sync_installed(self, _now: datetime | None = None) -> None:
        """Put the games installed on the consoles on the watchlist.

        Only games of the chosen catalogs, announced ones included, are added. A game
        that is no longer installed leaves the list, unless someone put it there
        themselves. Without an answer from every console nothing is taken off.
        """
        if not (self.watch_installed and self.can_watch_installed) or self.data is None:
            return
        if self._installed_lock.locked():
            return
        async with self._installed_lock:
            before = (self.consoles, self.installed_ids)
            found, complete = await self._async_read_installed()
            if found is None:
                if before[0] != self.consoles:
                    self.async_update_listeners()
                return
            # Catalog games may have no details yet; the list needs their dates.
            missing = [
                gid
                for gid in self._installed_candidates(found)
                if gid not in self._watch and gid not in self._dismissed and gid not in self._games
            ]
            if missing:
                await self._async_fetch_details(missing)
            if self._apply_installed(found, complete):
                if self.data is not None:
                    self._process_reminders()
                    self._process_watchlist(self.data)
                    self._schedule_precise_refresh(self.data)
                await self._async_watch_changed()
            elif before != (self.consoles, self.installed_ids):
                self.async_update_listeners()

    async def _async_read_installed(self) -> tuple[set[str] | None, bool]:
        players = self._xbox_players()
        self.consoles = len(players)
        found: set[str] = set()
        answered = 0
        for entity_id in players:
            state = self.hass.states.get(entity_id)
            if state is None or state.state == STATE_UNAVAILABLE:
                continue
            try:
                response = await self.hass.services.async_call(
                    MEDIA_PLAYER_DOMAIN,
                    SERVICE_BROWSE_MEDIA,
                    {
                        ATTR_ENTITY_ID: entity_id,
                        ATTR_MEDIA_CONTENT_TYPE: "game",
                        ATTR_MEDIA_CONTENT_ID: XBOX_GAMES_FOLDER,
                    },
                    blocking=True,
                    return_response=True,
                )
            except (HomeAssistantError, probatio.Invalid) as err:
                _LOGGER.debug("The installed games of %s could not be read: %s", entity_id, err)
                continue
            ids = _browsed_ids((response or {}).get(entity_id))
            if ids is None:
                _LOGGER.debug("The answer of %s holds no games", entity_id)
                continue
            found.update(ids)
            answered += 1
        if not answered:
            return None, False
        self.installed_ids = found
        self.installed_checked = dt_util.utcnow()
        return found, answered == len(players)

    def _installed_candidates(self, found: set[str]) -> dict[str, list[str]]:
        """Installed games of the chosen catalogs, with the platforms to follow them on.

        A console game is followed on the console and in the catalogs a console reads
        (EA Play, Ubisoft+ Classics), not on PC.
        """
        followed = [p for p in self.platforms if p != PLATFORM_PC]
        listed = {
            p: {
                gid
                for kind in (LIST_CATALOG, LIST_NEW, LIST_COMING, LIST_LEAVING)
                for gid in self._ids(p, kind)
            }
            for p in followed
        }
        result: dict[str, list[str]] = {}
        for game_id in sorted(found):
            platforms = [p for p in followed if game_id in listed[p]]
            if platforms:
                result[game_id] = platforms
        return result

    def _apply_installed(self, found: set[str], complete: bool) -> bool:
        changed = False
        for game_id, platforms in self._installed_candidates(found).items():
            if game_id in self._watch or game_id in self._dismissed:
                continue
            game = self._games.get(game_id)
            if game is None:
                continue
            item = self._new_item(game, SOURCE_INSTALLED)
            item.platforms = platforms
            # Installed before its arrival (a pre-download): tell when it can be played.
            item.arrival = [p for p in platforms if self.is_coming(game_id, p)]
            self._watch[game_id] = item
            changed = True
        if complete:
            for game_id in [
                g for g, i in self._watch.items() if i.source == SOURCE_INSTALLED and g not in found
            ]:
                del self._watch[game_id]
                changed = True
            if stale := self._dismissed - found:
                self._dismissed -= stale
                changed = True
        return changed

    # --- recommendations ------------------------------------------------------

    def recommendations(
        self, offset: int = 0, limit: int = RECOMMENDATIONS_LIMIT
    ) -> tuple[int, list[Entry]]:
        """Number of recommendations for the filter entities, and one page of them.

        A recommendation is a catalog game whose rating, weighted by its number of ratings
        (see RATING_PRIOR), reaches RECOMMENDATION_FLOOR; the best come first, at most
        RECOMMENDATIONS_MAX of them. The sensor holds the first page, the dashboard asks for
        the others (websocket command recommendations).
        """
        data = self.data
        if data is None:
            return 0, []
        platform = self.filters.get("platform", FILTER_ALL)
        genre = self.filters.get("genre", FILTER_ALL)
        cloud_only = bool(self.filters.get("cloud_only")) and self.has_cloud
        if platform != FILTER_ALL and platform in data.views:
            platforms = [platform]
        else:
            platforms = list(self.platforms)
        # The mean of the whole catalog, so that a filter does not change how a game ranks.
        rated = {
            game.id: game.rating
            for plat in self.platforms
            for game in self._games_of(data.views[plat].catalog_ids)
            if game.rating is not None
        }
        mean = sum(rated.values()) / len(rated) if rated else 0.0

        def weighted(game: Game) -> float:
            votes = game.rating_count or 0
            return (votes * (game.rating or 0) + RATING_PRIOR * mean) / (votes + RATING_PRIOR)

        scores = {
            gid: score
            for gid, game in self._games.items()
            if game.rating is not None and (score := weighted(game)) >= RECOMMENDATION_FLOOR
        }
        matches: dict[str, Entry] = {}
        for plat in platforms:
            for game in self._games_of(data.views[plat].catalog_ids):
                if game.id not in scores:
                    continue
                if genre != FILTER_ALL and genre not in game.genres:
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
                -scores[e.game.id],
                -(e.game.rating_count or 0),
                e.game.title.casefold(),
            ),
        )[:RECOMMENDATIONS_MAX]
        return len(ordered), ordered[offset : offset + limit]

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
            "watchlist": {
                "games": len(self._watch),
                "installed": sum(i.source == SOURCE_INSTALLED for i in self._watch.values()),
                "completed": sum(i.completed is not None for i in self._watch.values()),
                "arrival_reminders": sum(len(i.arrival) for i in self._watch.values()),
                "dismissed": len(self._dismissed),
                "days": self.watch_days,
                "watch_installed": self.watch_installed,
                "consoles": self.consoles,
                "installed_games": None if self.installed_ids is None else len(self.installed_ids),
            },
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
