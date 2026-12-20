"""Data model of a Game Pass product, parsed from the catalog responses."""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.util import dt as dt_util

from .const import (
    PLATFORM_CONSOLE,
    PLATFORM_PC,
    TBA_YEAR,
    TIER_PC,
    TIER_ULTIMATE,
    TIERS,
)
from .tiers import (
    CLOUD_TIERS,
    PASS_EA_PLAY,
    TIER_PASS,
    ULTIMATE_EXIT_PASSES,
    pass_ids,
)

# Microsoft's platform names, mapped to short, stable names for attributes.
_PLATFORM_NAMES = {
    "XboxSeriesX": "xbox_series",
    "XboxOne": "xbox_one",
    "PC": "pc",
    "XCloud": "cloud",
    "Handheld": "handheld",
}
_SLUG_RE = re.compile(r"[^a-z0-9]+")
# Control characters and the marks that turn the direction of text: a catalog text goes
# into sensor attributes, notifications and the context of AI agents on one line.
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]+")
# The longest title, name and genre kept; the real ones are far shorter.
TITLE_MAX = 150
NAME_MAX = 150
GENRE_MAX = 50
GENRES_MAX = 10
DESCRIPTION_MAX = 300
# Limits for the details a dashboard asks for when a game is opened.
FULL_DESCRIPTION_MAX = 5000
SCREENSHOTS_MAX = 12
TRAILERS_MAX = 3


@dataclass(slots=True)
class PassDates:
    """When a product joins and leaves one pass."""

    entry: datetime | None = None
    exit: datetime | None = None
    entry_tba: bool = False


@dataclass(slots=True)
class Game:
    """One product of the Game Pass catalog."""

    id: str
    title: str
    description: str | None = None
    developer: str | None = None
    publisher: str | None = None
    genres: list[str] = field(default_factory=list)
    release_date: datetime | None = None
    tile: str | None = None
    poster: str | None = None
    hero: str | None = None
    platforms: list[str] = field(default_factory=list)
    cloud: bool = False
    product_type: str | None = None
    rating: float | None = None
    rating_count: int | None = None
    size_bytes: int | None = None
    price: float | None = None
    price_formatted: str | None = None
    currency: str | None = None
    sale_price: float | None = None
    ea_play: bool = False
    age_rating: str | None = None
    xbox_title_id: str | None = None
    console_date: datetime | None = None
    passes: dict[str, PassDates] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Only values of the right type, parsed or restored from the store.

        A size as text or a title that is no text would stop every list and the search
        that hold the game, not only the game; a title goes on one line, without control
        characters, into attributes, notifications and the context of AI agents.
        """
        title = _text(self.title, TITLE_MAX)
        if not title:
            raise ValueError(f"Product {self.id} has no title")
        self.title = title
        self.developer = _text(self.developer, NAME_MAX)
        self.publisher = _text(self.publisher, NAME_MAX)
        self.genres = _genres(self.genres)
        self.platforms = [p for p in self.platforms or [] if isinstance(p, str)]
        for key in ("description", "tile", "poster", "hero", "product_type", "price_formatted"):
            setattr(self, key, _string(getattr(self, key)))
        for key in ("currency", "age_rating", "xbox_title_id"):
            setattr(self, key, _string(getattr(self, key)))
        rating = _number(self.rating)
        self.rating = None if rating is None else float(rating)
        count = _number(self.rating_count)
        self.rating_count = count if isinstance(count, int) else None
        size = _number(self.size_bytes)
        self.size_bytes = size if isinstance(size, int) and size > 0 else None
        self.price = _number(self.price)
        self.sale_price = _number(self.sale_price)

    # --- derived values -------------------------------------------------------

    @property
    def is_dlc(self) -> bool:
        """True for add-ons, season passes and other non-game products."""
        return self.product_type not in (None, "Game")

    def _pass_values(self, platform: str, tier: str) -> list[PassDates]:
        return [self.passes[pid] for pid in pass_ids(platform, tier) if pid in self.passes]

    def entry_date(self, platform: str, tier: str = TIER_ULTIMATE) -> datetime | None:
        """When the product joined (or joins) a plan on a platform.

        Only the passes of that plan and platform count: other passes (Premium) have
        their own dates, which would make old games look new. With Ultimate the console
        date of the mobile details comes first, and an EA Play game takes the EA Play
        date when its console or PC pass has none: it comes to Ultimate with EA Play.
        """
        ultimate = tier == TIER_ULTIMATE
        if ultimate and platform == PLATFORM_CONSOLE and self.console_date is not None:
            return self.console_date
        own = self._pass_values(platform, tier)
        for dates in own:
            if dates.entry is not None:
                return dates.entry
        if (
            tier not in (TIER_ULTIMATE, TIER_PC)
            or platform not in (PLATFORM_CONSOLE, PLATFORM_PC)
            or any(d.entry_tba for d in own)
        ):
            return None
        # Only EA Play lends its date; a PC date would make a console game look old.
        ea_play = self.passes.get(PASS_EA_PLAY)
        return ea_play.entry if ea_play is not None else None

    def entry_tba(self, platform: str, tier: str = TIER_ULTIMATE) -> bool:
        """True when the product is announced for the platform without a date."""
        values = self._pass_values(platform, tier)
        return bool(values) and all(d.entry_tba and d.entry is None for d in values)

    def exit_date(self, platform: str, tier: str = TIER_ULTIMATE) -> datetime | None:
        """When the product leaves a plan on a platform, if announced.

        With Ultimate an exit of any of its passes counts, since every pass of a game
        it holds is part of it. Other plans only count their own pass.
        """
        for dates in self._pass_values(platform, tier):
            if dates.exit is not None:
                return dates.exit
        if tier != TIER_ULTIMATE:
            return None
        exits = [
            d.exit
            for pid, d in self.passes.items()
            if pid in ULTIMATE_EXIT_PASSES and d.exit is not None
        ]
        return min(exits) if exits else None

    def tiers(self, now: datetime | None = None) -> list[str]:
        """The plans of the game, in TIERS order; every Game Pass game is in Ultimate.

        A game that can be played now lists the plans that hold it now: a later date
        of Premium does not put it there yet. An announced game lists the plans it
        comes to. PC Game Pass only counts for a game that runs on PC: Microsoft also
        puts its pass on games the store has for consoles only.
        """
        now = now or dt_util.utcnow()
        own = [self.passes[pid] for pid in ULTIMATE_EXIT_PASSES if pid in self.passes]
        coming = bool(own) and not any(d.entry is not None and d.entry <= now for d in own)
        no_pc = bool(self.platforms) and PLATFORM_PC not in self.platforms
        result = [TIER_ULTIMATE]
        for tier in TIERS:
            dates = self.passes.get(TIER_PASS[tier])
            if tier == TIER_ULTIMATE or dates is None or (tier == TIER_PC and no_pc):
                continue
            if dates.exit is not None and dates.exit <= now:
                continue
            started = dates.entry is not None and dates.entry <= now
            announced = not started and (dates.entry is not None or dates.entry_tba)
            if started or (coming and announced):
                result.append(tier)
        return result

    def has_cloud(self, tier: str = TIER_ULTIMATE) -> bool:
        """True when the game streams from the cloud with a plan."""
        return self.cloud and tier in CLOUD_TIERS

    def store_url(self, language: str) -> str:
        """Link to the product page on xbox.com."""
        slug = _SLUG_RE.sub("-", self.title.lower()).strip("-") or "game"
        return f"https://www.xbox.com/{language.lower()}/games/store/{slug}/{self.id}"

    def is_day_one(self, platform: str, tier: str = TIER_ULTIMATE) -> bool:
        """True when the game joins a plan on its release day."""
        entry = self.entry_date(platform, tier)
        if entry is None or self.release_date is None:
            return False
        return abs(entry - self.release_date) <= timedelta(days=2)

    def as_attribute(
        self,
        language: str,
        *,
        date: datetime | None = None,
        exit_date: datetime | None = None,
        tba: bool = False,
        day_one: bool = False,
        game_pass: list[str] | None = None,
        tier: str = TIER_ULTIMATE,
    ) -> dict[str, Any]:
        """Compact dictionary for entity attributes and event data."""
        data: dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "image": image_url(self.tile, 300),
            "hero": image_url(self.hero, 1280),
            "url": self.store_url(language),
            "date": date.isoformat() if date else None,
        }
        if tba:
            data["date_tba"] = True
        if exit_date is not None:
            data["exit"] = exit_date.isoformat()
        if day_one:
            data["day_one"] = True
        if game_pass is not None:
            data["game_pass"] = game_pass
        data.update(
            {
                "genres": self.genres,
                "rating": self.rating,
                "rating_count": self.rating_count,
                "platforms": self.platforms,
                # Whether it streams with the plan of the entry; PC Game Pass has no cloud.
                "cloud": self.has_cloud(tier),
                "tiers": self.tiers(),
                "size_gb": round(self.size_bytes / 1024**3, 1) if self.size_bytes else None,
                "price": self.price,
                "price_formatted": self.price_formatted,
                "release_date": self.release_date.date().isoformat() if self.release_date else None,
                "ea_play": self.ea_play,
                "dlc": self.is_dlc,
                "age_rating": self.age_rating,
                "xbox_title_id": self.xbox_title_id,
            }
        )
        return data

    # --- storage --------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialize for the integration's store."""
        data = asdict(self)
        for key in ("release_date", "console_date"):
            data[key] = data[key].isoformat() if data[key] else None
        data["passes"] = {
            pid: {
                "entry": d.entry.isoformat() if d.entry else None,
                "exit": d.exit.isoformat() if d.exit else None,
                "entry_tba": d.entry_tba,
            }
            for pid, d in self.passes.items()
        }
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Game:
        """Restore a game the store saved."""
        values = dict(data)
        for key in ("release_date", "console_date"):
            values[key] = _parse_date(values.get(key))
        values["passes"] = {
            pid: PassDates(
                entry=_parse_date(d.get("entry")),
                exit=_parse_date(d.get("exit")),
                entry_tba=bool(d.get("entry_tba")),
            )
            for pid, d in (values.get("passes") or {}).items()
        }
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in values.items() if k in known})


@dataclass(slots=True)
class GameMedia:
    """What a dashboard shows when a game is opened: full text, screenshots, trailers."""

    description: str | None = None
    screenshots: list[str] = field(default_factory=list)
    trailers: list[dict[str, str | None]] = field(default_factory=list)


def _https(url: Any) -> str | None:
    if not isinstance(url, str) or not url:
        return None
    if url.startswith("//"):
        url = f"https:{url}"
    return url if url.startswith("https://") else None


def parse_media(remote: dict[str, Any] | None) -> GameMedia:
    """Description, screenshots and trailers from a RemoteHighSapphire0 product."""
    remote = remote or {}
    description = remote.get("ProductDescription") or remote.get("ProductDescriptionShort")
    if isinstance(description, str):
        description = description.replace("\r\n", "\n").strip() or None
        if description and len(description) > FULL_DESCRIPTION_MAX:
            description = description[: FULL_DESCRIPTION_MAX - 1].rstrip() + "…"
    else:
        description = None

    screenshots: list[str] = []
    for shot in remote.get("Screenshots") or []:
        url = _https((shot or {}).get("URL") or (shot or {}).get("URI"))
        if url and url not in screenshots:
            screenshots.append(url)
    trailers: list[dict[str, str | None]] = []
    for trailer in remote.get("Trailers") or []:
        if not isinstance(trailer, dict):
            continue
        formats = trailer.get("FormatURL") or {}
        hls = _https(formats.get("Hls"))
        if not hls:
            continue
        trailers.append(
            {
                "title": trailer.get("Caption") or trailer.get("Title") or None,
                "hls": hls,
                "preview": _https(trailer.get("PreviewImageURL")),
            }
        )
    return GameMedia(
        description=description,
        screenshots=screenshots[:SCREENSHOTS_MAX],
        trailers=trailers[:TRAILERS_MAX],
    )


def image_url(url: str | None, width: int) -> str | None:
    """Full image URL, scaled down by Microsoft's image service; only over https."""
    url = _https(url)
    if url is None:
        return None
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}w={width}"


def _text(value: Any, limit: int | None = None) -> str | None:
    """A catalog text on one line: no control characters, single spaces, cut at limit."""
    if not isinstance(value, str):
        return None
    text = " ".join(_CONTROL_RE.sub(" ", value).split())
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text or None


def _string(value: Any) -> str | None:
    """A short value of the catalog (a price, a code) as it is, if it is a text."""
    return value if isinstance(value, str) and value else None


def _first_text(limit: int | None, *values: Any) -> str | None:
    """The first of the values that is a text that is not empty."""
    for value in values:
        if text := _text(value, limit):
            return text
    return None


def _number(value: Any) -> float | None:
    """A number of the catalog; True, False, NaN and infinity are none."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) else None


def _genres(*values: Any) -> list[str]:
    """The genres of the first list that has any, each once."""
    for value in values:
        if not value or not isinstance(value, list):
            continue
        genres: list[str] = []
        for item in value:
            genre = _text(item, GENRE_MAX)
            if genre and genre not in genres:
                genres.append(genre)
        if genres:
            return genres[:GENRES_MAX]
    return []


def _parse_date(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.UTC)
    return parsed


def _parse_pass_date(value: Any) -> tuple[datetime | None, bool]:
    """Parse a pass date; the second value is True for 'date not announced'."""
    parsed = _parse_date(value)
    if parsed is not None and parsed.year >= TBA_YEAR:
        return None, True
    return parsed, False


def _image(remote: dict[str, Any], mobile: dict[str, Any], remote_key: str, mobile_key: str):
    value = (remote.get(remote_key) or {}).get("URL") or (mobile.get(mobile_key) or {}).get("URI")
    return value if isinstance(value, str) and value else None


def _platforms(remote: dict[str, Any], mobile: dict[str, Any]) -> list[str]:
    available = remote.get("AvailablePlatforms")
    if available:
        return [_PLATFORM_NAMES[p] for p in available if p in _PLATFORM_NAMES]
    result: list[str] = []
    generations = mobile.get("XboxConsoleGenCompatible") or []
    allowed = mobile.get("AllowedPlatforms") or []
    if "Windows.Xbox" in allowed:
        if "ConsoleGen9" in generations:
            result.append("xbox_series")
        if "ConsoleGen8" in generations:
            result.append("xbox_one")
    if "Windows.Desktop" in allowed:
        result.append("pc")
    return result


def parse_game(
    store_id: str, remote: dict[str, Any] | None, mobile: dict[str, Any] | None
) -> Game | None:
    """Build a game from the two product responses; None if neither has a title."""
    remote = remote or {}
    mobile = mobile or {}
    title = _first_text(TITLE_MAX, remote.get("ProductTitle"), mobile.get("ProductTitle"))
    if not title:
        return None

    passes: dict[str, PassDates] = {}
    for pass_id, dates in (remote.get("PassMetadataByPassProductId") or {}).items():
        if not isinstance(dates, dict):
            continue
        entry, tba = _parse_pass_date(dates.get("EntryDateUTC"))
        exit_, _ = _parse_pass_date(dates.get("ExitDateUTC"))
        passes[pass_id] = PassDates(entry=entry, exit=exit_, entry_tba=tba)

    console_date, console_tba = _parse_pass_date(mobile.get("ConsoleComingSoonDate"))
    price = (remote.get("AnonymousPrice") or {}).get("MSRP") or {}
    sale = (remote.get("AnonymousPrice") or {}).get("SalePrice") or {}
    review_count = mobile.get("ReviewCount")
    platforms = _platforms(remote, mobile)
    content_rating = mobile.get("ContentRating") or {}
    description = remote.get("ProductDescriptionShort") or None
    if not isinstance(description, str):
        description = None
    if description and len(description) > DESCRIPTION_MAX:
        description = description[: DESCRIPTION_MAX - 1].rstrip() + "…"

    return Game(
        id=store_id,
        title=title,
        description=description,
        developer=_first_text(NAME_MAX, remote.get("DeveloperName"), mobile.get("DeveloperName")),
        publisher=_first_text(NAME_MAX, remote.get("PublisherName"), mobile.get("PublisherName")),
        genres=_genres(
            remote.get("LocalizedCategories"), remote.get("Categories"), mobile.get("Categories")
        ),
        release_date=_parse_pass_date(
            remote.get("OriginalReleaseDate") or mobile.get("OriginalReleaseDate")
        )[0],
        tile=_image(remote, mobile, "Image_Tile", "ImageTile"),
        poster=_image(remote, mobile, "Image_Poster", "ImagePoster"),
        hero=_image(remote, mobile, "Image_Hero", "ImageHero"),
        platforms=platforms,
        cloud="cloud" in platforms or bool(remote.get("XCloudTitleId")),
        # The checks of the types are those of Game itself.
        product_type=mobile.get("ProductType"),
        rating=mobile.get("ReviewScore") if review_count else None,
        rating_count=review_count,
        size_bytes=mobile.get("ApproximateSizeInBytes"),
        price=price.get("value"),
        price_formatted=price.get("formattedValue"),
        currency=price.get("currencyCode"),
        sale_price=sale.get("value"),
        ea_play=bool(mobile.get("IsEAPlay")) or PASS_EA_PLAY in passes,
        age_rating=content_rating.get("RatingValue"),
        xbox_title_id=_string(remote.get("XboxTitleId")) or _string(mobile.get("XboxTitleId")),
        console_date=None if console_tba else console_date,
        passes=passes,
    )
