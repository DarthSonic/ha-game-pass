"""The search page: text, filters with counts, order, pages and the websocket command."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.xbox_game_pass.search import (
    SEARCH_GROUPS,
    _price_limits,
    catalog_search,
    needed_plan,
)
from custom_components.xbox_game_pass.watchlist import (
    STATUS_AVAILABLE,
    STATUS_COMING,
    STATUS_LEAVING,
    normalize_title,
)

from .conftest import FakeCatalog, make_entry, sigl
from .test_init import setup
from .test_reminders import ARMATUS
from .test_watchlist import HOUSE_FLIPPER

ALL = 1000


def search(entry: MockConfigEntry, **kwargs: Any) -> dict[str, Any]:
    """Every game of a search, on one page."""
    kwargs.setdefault("limit", ALL)
    return catalog_search(entry.runtime_data, **kwargs)


def ids(result: dict[str, Any]) -> set[str]:
    """The ids of the games found."""
    return {game["id"] for game in result["games"]}


def facet(result: dict[str, Any], group: str) -> dict[str, int]:
    """The values of a filter with their numbers."""
    return dict(result["facets"][group])


async def test_everything_without_a_search(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Without text and filters every known game shows, in the state game_state gives it."""
    await setup(hass, entry)
    coordinator = entry.runtime_data
    result = search(entry)
    known = [g for g in coordinator.known_games() if not g.is_dlc]
    assert result["total"] == len(result["games"]) > 30
    assert ids(result) <= {g.id for g in known}
    assert result["partial"] == "off"  # the catalog's details are off in these tests
    assert set(result["facets"]) == set(SEARCH_GROUPS)
    assert result["currency"] == "EUR"

    states = {"available": STATUS_AVAILABLE, "new": STATUS_AVAILABLE}
    for game in result["games"]:
        state = coordinator.game_state(game["id"])
        assert states.get(game["status"], game["status"]) == state.status, game["title"]
        assert game["game_pass"] == state.entry.game_pass, game["title"]
    # Leaving games say how many days they have left, as in the lists.
    house = next(g for g in result["games"] if g["id"] == HOUSE_FLIPPER)
    assert house["status"] == STATUS_LEAVING
    assert house["exit"].startswith("2027-01-01")
    assert house["days_left"] == 14
    armatus = next(g for g in result["games"] if g["id"] == ARMATUS)
    assert armatus["status"] == STATUS_COMING
    assert armatus["date"].startswith("2027-01-07")
    # The numbers of a filter add up to the games: each game has one plan.
    assert sum(facet(result, "plan").values()) == result["total"]
    # New and leaving games can be played now: "available" counts them too.
    status = facet(result, "status")
    assert status["available"] + status["coming"] == result["total"]
    assert status["new"] > 0 and status["leaving"] > 0


async def test_text(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """Every word is looked for in title, developer and publisher; titles come first."""
    await setup(hass, entry)
    doom = search(entry, query="Doom")
    titles = [g["title"] for g in doom["games"]]
    assert titles and all("doom" in normalize_title(t) for t in titles)
    # By the developer: id Software made them all.
    by_developer = search(entry, query="id software")
    assert ids(doom) <= ids(by_developer)
    # A title that is the text comes first, then those starting so.
    exact = search(entry, query="DOOM Eternal: The Ancient Gods, Part Two")
    assert exact["games"][0]["title"] == "DOOM Eternal: The Ancient Gods, Part Two"
    # Words in any order, case and punctuation aside.
    assert ids(search(entry, query="gods ancient")) == ids(search(entry, query="Ancient Gods"))
    assert search(entry, query="zelda")["total"] == 0
    # The publisher finds its games, also in the middle of the title list.
    electronic = search(entry, query="electronic arts")
    assert electronic["total"] == facet(search(entry), "publisher")["Electronic Arts"]


async def test_filters(hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry) -> None:
    """Values of one filter are alternatives; filters and switches narrow each other."""
    await setup(hass, entry)
    everything = search(entry)
    games = {g["id"]: g for g in everything["games"]}
    genres = facet(everything, "genre")

    shooter = search(entry, filters={"genre": ["Shooter"]})
    assert shooter["total"] == genres["Shooter"]
    assert all("Shooter" in g["genres"] for g in shooter["games"])
    other = next(g for g, n in genres.items() if n and g != "Shooter")
    second = search(entry, filters={"genre": [other]})
    assert second["total"] and ids(second) != ids(shooter)
    both = search(entry, filters={"genre": ["Shooter", other]})
    assert ids(both) == ids(shooter) | ids(second)

    on_pc = search(entry, filters={"genre": ["Shooter"], "platform": ["pc"]})
    assert ids(on_pc) == {i for i in ids(shooter) if "pc" in games[i]["game_pass"]}
    # The platform decides how a game shows: only its pass on that platform counts.
    assert all(g["game_pass"] == ["pc"] for g in on_pc["games"])

    cloud = search(entry, filters={"flags": ["cloud"]})
    assert 0 < cloud["total"] < everything["total"]
    assert ids(cloud) == {i for i, g in games.items() if g["cloud"]}
    day_one = search(entry, filters={"flags": ["day_one"]})
    cloud_day_one = search(entry, filters={"flags": ["cloud", "day_one"]})
    assert day_one["total"] and ids(cloud_day_one) == ids(cloud) & ids(day_one)
    assert ids(cloud_day_one) != ids(cloud) | ids(day_one)  # both, not either

    plan = search(entry, filters={"plan": ["both"]})
    assert plan["total"] == facet(everything, "plan")["both"]
    for game in plan["games"]:
        product = entry.runtime_data.data.games[game["id"]]
        assert needed_plan(product, game["game_pass"]) == "both"

    years = search(entry, filters={"year": ["2025", "2026"]})
    assert years["total"] and all(g["release_date"][:4] in {"2025", "2026"} for g in years["games"])
    sixteen = search(entry, filters={"age": ["USK ab 16 Jahren"]})
    assert sixteen["total"] and all(g["age_rating"] == "USK ab 16 Jahren" for g in sixteen["games"])
    small = search(entry, filters={"size": ["s"]})
    assert small["total"] and all(g["size_gb"] < 10 for g in small["games"])
    free = search(entry, filters={"price": ["free"]})
    assert free["total"] and all(g["price"] == 0 for g in free["games"])
    good = search(entry, filters={"rating": ["4.5"]})
    assert good["total"] and all(g["rating"] >= 4.5 for g in good["games"])
    coming = search(entry, filters={"status": ["coming"]})
    assert coming["total"] and all(g["status"] == STATUS_COMING for g in coming["games"])
    # A value no game has finds nothing, and does not break the search.
    assert search(entry, filters={"publisher": ["Nobody"]})["total"] == 0
    assert search(entry, filters={"unknown": ["x"]})["total"] == everything["total"]


async def test_counts_of_the_filters(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Each value counts the games it would show, with the other filters as they are set."""
    await setup(hass, entry)
    chosen = {"genre": ["Shooter"], "flags": ["cloud"]}
    result = search(entry, filters=chosen)
    # Another genre would add its games: counted without the genre filter.
    for genre, count in facet(result, "genre").items():
        alone = search(entry, filters={"genre": [genre], "flags": ["cloud"]})
        assert count == alone["total"], genre
    # Each platform alone, the other filters as they are.
    for platform, count in facet(result, "platform").items():
        alone = search(entry, filters={**chosen, "platform": [platform]})
        assert count == alone["total"], platform
    # A switch counts what is left with it on as well.
    flags = facet(result, "flags")
    assert flags["cloud"] == result["total"]
    with_day_one = search(entry, filters={**chosen, "flags": ["cloud", "day_one"]})
    assert flags["day_one"] == with_day_one["total"]
    # Publishers follow the text, too.
    doom = search(entry, query="doom")
    assert facet(doom, "publisher") == {
        **dict.fromkeys(facet(search(entry), "publisher"), 0),
        "Bethesda Softworks": doom["total"],
    }


async def test_order_and_pages(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Each order is stable, and the pages are pieces of it."""
    await setup(hass, entry)
    by_title = search(entry)["games"]
    keys = [(g["title"].casefold(), g["id"]) for g in by_title]
    assert keys == sorted(keys)

    rated = search(entry, sort="rating")["games"]
    ratings = [g["rating"] for g in rated if g["rating"] is not None]
    assert ratings == sorted(ratings, reverse=True)
    assert all(g["rating"] is None for g in rated[len(ratings) :])

    added = search(entry, sort="added")["games"]
    coming = [g["status"] == STATUS_COMING for g in added]
    assert coming == sorted(coming)  # the games there now first, the announced ones after
    present = [g["date"] for g in added if g["status"] != STATUS_COMING and g["date"]]
    assert present == sorted(present, reverse=True)

    released = [g["release_date"] for g in search(entry, sort="released")["games"]]
    dated = [d for d in released if d]
    assert dated == sorted(dated, reverse=True)

    pages = [search(entry, offset=offset, limit=7)["games"] for offset in range(0, 70, 7)]
    assert [g["id"] for page in pages for g in page] == [g["id"] for g in by_title]
    assert search(entry, offset=ALL, limit=7)["games"] == []


async def test_names_of_publishers(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Stray spaces, breaks and the case of a name do not make two values of it."""
    coming = sigl("console", "coming")
    names = [
        ("9TESTNAME001", "Testverlag ", "Studio  Eins,\r\n Zwei"),
        ("9TESTNAME002", "Testverlag", "Studio Eins, Zwei"),
        ("9TESTNAME003", " Testverlag", "studio eins, zwei"),
        ("9TESTNAME004", "TESTVERLAG", ""),
        ("9TESTNAME005", "Testverlag", "ZWEITES STUDIO"),
        ("9TESTNAME006", "Testverlag", "Zweites Studio"),
    ]
    for product_id, publisher, developer in names:
        catalog.add_product(
            product_id,
            like=ARMATUS,
            ProductTitle=f"Namenstest {product_id[-1]}",
            PublisherName=publisher,
            DeveloperName=developer,
        )
    catalog.set_ids(coming, [*(n[0] for n in names), *catalog.ids(coming)])
    await setup(hass, entry)
    result = search(entry, query="namenstest")
    assert result["total"] == 6
    publishers = {k: n for k, n in facet(result, "publisher").items() if n}
    # The spelling most games have stands for all of them.
    assert publishers == {"Testverlag": 6}
    developers = {k: n for k, n in facet(result, "developer").items() if n}
    # Of two equally common spellings, the one not in capitals.
    assert developers == {"Studio Eins, Zwei": 3, "Zweites Studio": 2}
    chosen = search(entry, filters={"publisher": ["Testverlag"]})
    assert ids(chosen) == {n[0] for n in names}


async def test_watchlist_switch(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The watchlist is read at each search: a game put on it is found at once."""
    await setup(hass, entry)
    assert facet(search(entry), "flags")["watched"] == 0
    await entry.runtime_data.async_set_watch(HOUSE_FLIPPER, True)
    result = search(entry, filters={"flags": ["watched"]})
    assert ids(result) == {HOUSE_FLIPPER}


async def test_index_follows_the_data(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A new state of the data builds the index anew."""
    await setup(hass, entry)
    house = next(g for g in search(entry)["games"] if g["id"] == HOUSE_FLIPPER)
    assert house["status"] == STATUS_LEAVING
    for platform in ("console", "pc"):
        catalog.set_ids(sigl(platform, "leaving"), [])
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    after = {g["id"]: g for g in search(entry)["games"]}
    assert after.get(HOUSE_FLIPPER, {}).get("status") != STATUS_LEAVING


async def test_with_the_whole_catalog(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """With the catalog's details on, more games are found and none is said to be missing."""
    lists_only = make_entry()
    await setup(hass, lists_only)
    fewer = search(lists_only)["total"]
    await hass.config_entries.async_unload(lists_only.entry_id)

    entry = make_entry(catalog_details=True)
    await setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    result = search(entry)
    assert result["partial"] is None
    assert result["total"] >= fewer


async def test_one_platform_and_one_plan(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """One platform needs no platform filter; PC Game Pass streams nothing."""
    entry = make_entry(tier="pc_game_pass", platforms=["pc"])
    await setup(hass, entry)
    result = search(entry)
    assert "platform" not in result["facets"]
    assert "cloud" not in facet(result, "flags")
    assert all(g["game_pass"] == ["pc"] for g in result["games"])


async def test_websocket(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """The dashboard asks page by page; the values of the filters only when it needs them."""
    await setup(hass, entry)
    client = await hass_ws_client(hass)

    async def ask(**message: Any) -> dict[str, Any]:
        await client.send_json_auto_id({"type": "xbox_game_pass/search_catalog", **message})
        return await client.receive_json()

    first = await ask(filters={"genre": ["Shooter"]})
    assert first["success"]
    answer = first["result"]
    assert answer["total"] == search(entry, filters={"genre": ["Shooter"]})["total"]
    assert len(answer["games"]) == min(20, answer["total"])
    assert "facets" in answer and answer["price_limits"]
    page = (await ask(offset=20, facets=False))["result"]
    assert "facets" not in page
    assert page["games"] == search(entry, offset=20, limit=20)["games"]
    assert (await ask(entry_id=entry.entry_id, query="doom"))["result"]["total"] > 0

    for wrong in (
        {"sort": "price"},
        {"limit": 51},
        {"offset": -1},
        {"filters": {"color": ["red"]}},
        {"filters": {"genre": "Shooter"}},
        {"query": "x" * 101},
    ):
        assert not (await ask(**wrong))["success"], wrong
    missing = await ask(entry_id="nope")
    assert missing["error"]["code"] == "not_found"


@pytest.mark.parametrize(
    ("prices", "limits"),
    [
        ([4.99, 9.99, 14.99, 19.99, 29.99, 39.99, 59.99, 69.99], [15, 30, 60]),
        ([1490, 2990, 4990, 7678, 8580, 9900], [3000, 8000]),
        ([9.99, 9.99, 9.99, 9.99], [10]),
        ([5.0, 6.0], []),
    ],
)
def test_price_limits(prices: list[float], limits: list[float]) -> None:
    """The limits of the price filter are round numbers in every currency."""
    assert _price_limits(sorted(prices)) == limits
