"""The watchlist: games someone keeps an eye on, from their announcement to their departure.

A game gets on the list from the dashboard ("Watch", or a reminder for its arrival), or on
its own while it is installed on a console. The list sends a reminder when a game arrives
on a platform someone asked for, when Microsoft announces that it leaves, and once more a
few days before it leaves. The same entries are shown by a sensor (for the dashboard) and
by a to-do list.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from .const import SOURCE_PLATFORMS

if TYPE_CHECKING:
    from .models import Game

SOURCE_MANUAL = "manual"
SOURCE_INSTALLED = "installed"

STATUS_COMING = "coming"
STATUS_AVAILABLE = "available"
STATUS_LEAVING = "leaving"
STATUS_GONE = "gone"


@dataclass(slots=True)
class WatchItem:
    """One game on the watchlist."""

    game_id: str
    title: str
    image: str | None
    url: str
    created: datetime
    source: str = SOURCE_MANUAL
    # Where an installed game was found; empty means every chosen platform.
    platforms: list[str] = field(default_factory=list)
    # Platforms with a reminder for the game's arrival that has not been sent yet.
    arrival: list[str] = field(default_factory=list)
    # Per platform the exit date (ISO) already reported: when it was announced, and the
    # last call a few days before.
    announced: dict[str, str] = field(default_factory=dict)
    final: dict[str, str] = field(default_factory=dict)
    completed: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize for the store."""
        return {
            "game_id": self.game_id,
            "title": self.title,
            "image": self.image,
            "url": self.url,
            "created": self.created.isoformat(),
            "source": self.source,
            "platforms": list(self.platforms),
            "arrival": list(self.arrival),
            "announced": dict(self.announced),
            "final": dict(self.final),
            "completed": self.completed.isoformat() if self.completed else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WatchItem:
        """Read from the store."""
        created = dt_util.parse_datetime(str(data.get("created") or "")) or dt_util.utcnow()
        completed = dt_util.parse_datetime(str(data.get("completed") or ""))
        source = data.get("source")
        return cls(
            game_id=str(data["game_id"]),
            title=str(data.get("title") or data["game_id"]),
            image=data.get("image"),
            url=str(data.get("url") or ""),
            created=created,
            source=source if source in (SOURCE_MANUAL, SOURCE_INSTALLED) else SOURCE_MANUAL,
            platforms=_platforms(data.get("platforms")),
            arrival=_platforms(data.get("arrival")),
            announced=_dates(data.get("announced")),
            final=_dates(data.get("final")),
            completed=completed,
        )


def _platforms(value: Any) -> list[str]:
    items = value if isinstance(value, list) else []
    return [p for p in SOURCE_PLATFORMS if p in items]


def _dates(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(k): str(v) for k, v in value.items() if k in SOURCE_PLATFORMS}


def from_reminders(raw: Iterable[Any]) -> dict[str, WatchItem]:
    """The watchlist made from the reminders of 0.2 and 0.3: one entry per game."""
    items: dict[str, WatchItem] = {}
    for data in raw:
        if not isinstance(data, dict):
            continue
        try:
            game_id = str(data["game_id"])
            platform = str(data["platform"])
        except KeyError:
            continue
        if platform not in SOURCE_PLATFORMS:
            continue
        item = items.get(game_id)
        if item is None:
            created = dt_util.parse_datetime(str(data.get("created") or "")) or dt_util.utcnow()
            item = items[game_id] = WatchItem(
                game_id=game_id,
                title=str(data.get("title") or game_id),
                image=data.get("image"),
                url=str(data.get("url") or ""),
                created=created,
            )
        if platform not in item.arrival:
            item.arrival = [p for p in SOURCE_PLATFORMS if p in (*item.arrival, platform)]
    return items


_MARKS = re.compile(r"[™®©]")
_NON_WORD = re.compile(r"[\W_]+")


def normalize_title(title: str) -> str:
    """A title as it is compared: no trademark signs, case or punctuation."""
    text = _MARKS.sub("", unicodedata.normalize("NFKC", title)).casefold()
    return _NON_WORD.sub(" ", text).strip()


def find_game(title: str, games: Iterable[Game]) -> Game | None:
    """The game of a typed title: the same title, else the one title that starts so.

    Games come before their add-ons, and the order of the given games decides between
    two of the same title.
    """
    wanted = normalize_title(title)
    if not wanted:
        return None
    ordered = sorted(games, key=lambda g: g.is_dlc)
    exact = [g for g in ordered if normalize_title(g.title) == wanted]
    if exact:
        return exact[0]
    for test in (
        lambda name: name.startswith(f"{wanted} "),
        lambda name: f" {wanted} " in f" {name} ",
    ):
        matches = {g.id: g for g in ordered if not g.is_dlc and test(normalize_title(g.title))}
        if len(matches) == 1:
            return next(iter(matches.values()))
        if matches:
            return None
    return None


def to_reminders(items: Iterable[WatchItem]) -> list[dict[str, Any]]:
    """The waiting arrival reminders in the format of 0.3, so a downgrade keeps them."""
    return [
        {
            "game_id": item.game_id,
            "platform": platform,
            "title": item.title,
            "image": item.image,
            "url": item.url,
            "created": item.created.isoformat(),
        }
        for item in items
        for platform in item.arrival
    ]
