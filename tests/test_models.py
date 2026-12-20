"""Parsing of captured catalog products."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

import pytest

from custom_components.xbox_game_pass.models import TITLE_MAX, Game, image_url, parse_game
from custom_components.xbox_game_pass.tiers import TIER_PASS

from .conftest import load_fixture

REMOTE = load_fixture("products_remote.json")["Products"]
MOBILE = load_fixture("products_mobile.json")["Products"]


def game(product_id: str) -> Game:
    """Parse one captured product."""
    parsed = parse_game(product_id, REMOTE.get(product_id), MOBILE.get(product_id))
    assert parsed is not None
    return parsed


def test_add_on_is_dlc() -> None:
    """Starfield: Shattered Space is an add-on ("Durable"), not a game."""
    starfield = game("9N77PDNB7CWZ")
    assert starfield.is_dlc
    assert starfield.entry_date("console") == datetime(2026, 12, 17, 1, tzinfo=UTC)


def test_leaving_game() -> None:
    """House Flipper: dates, platforms, price and links."""
    house_flipper = game("9NBFGKQLMV33")
    assert not house_flipper.is_dlc
    assert house_flipper.entry_date("console") == datetime(2022, 6, 30, tzinfo=UTC)
    assert house_flipper.exit_date("console") == datetime(2027, 1, 1, 10, tzinfo=UTC)
    assert house_flipper.exit_date("pc") == datetime(2027, 1, 1, 10, tzinfo=UTC)
    assert house_flipper.platforms == ["pc", "xbox_one", "xbox_series", "cloud", "handheld"]
    assert house_flipper.cloud
    assert house_flipper.price == 21.49
    assert house_flipper.currency == "EUR"
    assert house_flipper.genres == ["Simulation"]
    assert (
        house_flipper.store_url("de-DE")
        == "https://www.xbox.com/de-de/games/store/house-flipper/9NBFGKQLMV33"
    )
    attribute = house_flipper.as_attribute("de-DE")
    assert attribute["image"].startswith("https://store-images.s-microsoft.com/")
    assert attribute["image"].endswith("?w=300")
    assert attribute["dlc"] is False


def test_placeholder_release_date_is_none() -> None:
    """Microsoft writes 9998-12-30 for 'not announced'."""
    witchbrook = game("9P54Q8W3TF4W")
    assert witchbrook.release_date is None
    assert witchbrook.entry_date("console") == datetime(2027, 1, 28, 12, tzinfo=UTC)


def test_ea_play_game_without_console_date() -> None:
    """An EA Play game came to console Game Pass with EA Play: it takes that date."""
    mysims = game("9N74KFV7253H")
    assert mysims.ea_play
    assert mysims.entry_date("ea_play") == datetime(2026, 11, 5, 17, tzinfo=UTC)
    assert mysims.entry_date("console") == datetime(2026, 11, 5, 17, tzinfo=UTC)


def test_only_ea_play_dates_are_borrowed() -> None:
    """A newer Premium date makes no game new; only EA Play fills a missing date."""
    parsed = parse_game(
        "TEST",
        {
            "ProductTitle": "Old",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K6L8": {"EntryDateUTC": "2022-06-30T00:00:00Z"},
                "CFQ7TTC0P85B": {"EntryDateUTC": "2026-12-15T00:00:00Z"},
            },
        },
        None,
    )
    assert parsed is not None
    assert parsed.entry_date("console") == datetime(2022, 6, 30, tzinfo=UTC)
    assert parsed.entry_date("pc") is None  # the Premium date is not taken
    assert parsed.entry_date("ea_play") is None

    pc_only = parse_game(
        "TEST3",
        {
            "ProductTitle": "PC date only",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0KGQ8": {"EntryDateUTC": "2021-03-01T00:00:00Z"},
            },
        },
        None,
    )
    assert pc_only is not None
    assert pc_only.entry_date("console") is None  # the PC date is not taken either

    both = parse_game(
        "TEST2",
        {
            "ProductTitle": "EA game",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K5DH": {"EntryDateUTC": "2026-11-05T17:00:00Z"},
                "CFQ7TTC0P85B": {"EntryDateUTC": "2026-12-15T00:00:00Z"},
            },
        },
        None,
    )
    assert both is not None
    assert both.entry_date("pc") == datetime(2026, 11, 5, 17, tzinfo=UTC)


def test_pc_variant_pass_is_not_ea_play() -> None:
    """CFQ7TTC0K5DJ sits on PC games too; it does not mean EA Play."""
    doom = game("9N9LXX68LKWF")
    assert not doom.ea_play
    assert doom.entry_date("pc") == datetime(2026, 12, 17, tzinfo=UTC)


def test_date_to_be_announced() -> None:
    """A pass date in the year 9998 means the date is not known yet."""
    parsed = parse_game(
        "TEST",
        {
            "ProductTitle": "Soon",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K6L8": {"EntryDateUTC": "9998-12-30T00:00:00Z"}
            },
        },
        None,
    )
    assert parsed is not None
    assert parsed.entry_date("console") is None
    assert parsed.entry_tba("console")
    assert not parsed.entry_tba("pc")


def test_dates_of_a_plan() -> None:
    """Each plan has the dates of its own pass; Premium does not take Ultimate's."""
    trials = game("9NHMR19TS1M0")  # in Ultimate since 2024, in Premium since 2025
    assert trials.entry_date("console") == datetime(2024, 9, 26, 11, tzinfo=UTC)
    assert trials.entry_date("console", "premium") == datetime(2025, 7, 2, tzinfo=UTC)
    assert trials.exit_date("console", "premium") == datetime(2027, 1, 1, 10, tzinfo=UTC)
    arkheron = game("9NFZHXPSB473")  # not in Premium
    assert arkheron.entry_date("console", "premium") is None
    assert arkheron.exit_date("console", "premium") is None
    assert arkheron.exit_date("console") == datetime(2027, 1, 1, 10, tzinfo=UTC)
    # An EA Play game does not come to Premium with EA Play.
    mysims = game("9N74KFV7253H")
    assert mysims.entry_date("console", "premium") is None
    assert mysims.entry_date("pc", "pc_game_pass") == datetime(2026, 11, 5, 17, tzinfo=UTC)


def test_exit_of_another_plan_is_not_ultimates() -> None:
    """A game that leaves Premium stays in Ultimate."""
    parsed = parse_game(
        "TEST",
        {
            "ProductTitle": "Moves up",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K6L8": {"EntryDateUTC": "2022-06-30T00:00:00Z"},
                "CFQ7TTC0P85B": {
                    "EntryDateUTC": "2025-10-01T00:00:00Z",
                    "ExitDateUTC": "2027-01-10T00:00:00Z",
                },
                "CFQ7TTC10QFD": {"ExitDateUTC": "2026-12-20T00:00:00Z"},
            },
        },
        None,
    )
    assert parsed is not None
    assert parsed.exit_date("console") is None
    assert parsed.exit_date("console", "premium") == datetime(2027, 1, 10, tzinfo=UTC)


def test_plans_of_a_game() -> None:
    """The plans that hold a game now or have it announced."""
    now = datetime(2026, 12, 18, 12, tzinfo=UTC)
    assert game("9NJL0P4CT2NZ").tiers(now) == ["ultimate", "premium", "essential"]
    assert game("9NB9DVK9HXVF").tiers(now) == ["ultimate", "pc_game_pass"]
    assert game("9N5NPMGBPCCR").tiers(now) == ["ultimate", "pc_game_pass", "premium"]
    assert game("BT5P2X999VH2").tiers(now) == ["ultimate"]  # Fortnite: Ultimate perks
    # In Ultimate now, in Premium only from next month: not in Premium yet.
    parsed = parse_game(
        "TEST",
        {
            "ProductTitle": "Moves down",
            "PassMetadataByPassProductId": {
                "CFQ7TTC0K6L8": {"EntryDateUTC": "2024-01-10T00:00:00Z"},
                "CFQ7TTC0P85B": {"EntryDateUTC": "2027-01-15T00:00:00Z"},
            },
        },
        None,
    )
    assert parsed is not None
    assert parsed.tiers(now) == ["ultimate"]
    # The pass of PC Game Pass on a game the store has for consoles only does not count.
    passes = {
        TIER_PASS["ultimate"]: {"EntryDateUTC": "2027-01-15T00:00:00Z"},
        TIER_PASS["pc_game_pass"]: {"EntryDateUTC": "2027-01-15T00:00:00Z"},
    }
    console_only = parse_game(
        "TEST",
        {
            "ProductTitle": "Console only",
            "AvailablePlatforms": ["XboxSeriesX"],
            "PassMetadataByPassProductId": passes,
        },
        None,
    )
    assert console_only is not None
    assert console_only.tiers(now) == ["ultimate"]
    unknown = parse_game(
        "TEST", {"ProductTitle": "Unknown", "PassMetadataByPassProductId": passes}, None
    )
    assert unknown is not None
    assert unknown.tiers(now) == ["ultimate", "pc_game_pass"]  # no platforms known: as told
    # After the exit date the game is no longer in the plan.
    later = datetime(2027, 1, 2, tzinfo=UTC)
    assert "premium" in game("9NHMR19TS1M0").tiers(now)
    assert "premium" not in game("9NHMR19TS1M0").tiers(later)


def test_cloud_depends_on_the_plan() -> None:
    """PC Game Pass includes no cloud gaming."""
    house_flipper = game("9NBFGKQLMV33")
    assert house_flipper.has_cloud("ultimate")
    assert house_flipper.has_cloud("essential")
    assert not house_flipper.has_cloud("pc_game_pass")
    assert house_flipper.as_attribute("de-DE", tier="pc_game_pass")["cloud"] is False
    assert house_flipper.as_attribute("de-DE")["tiers"] == ["ultimate", "pc_game_pass", "premium"]


def test_round_trip_through_store() -> None:
    """A game survives being saved and restored."""
    house_flipper = game("9NBFGKQLMV33")
    assert Game.from_dict(house_flipper.to_dict()) == house_flipper


def test_without_title_is_skipped() -> None:
    """A product without a title is no game."""
    assert parse_game("X", {}, {}) is None


def test_image_url() -> None:
    """Protocol-relative URLs get https and a width; other addresses are no image."""
    assert image_url("//img.example/a", 300) == "https://img.example/a?w=300"
    assert image_url("https://img.example/a?x=1", 300) == "https://img.example/a?x=1&w=300"
    assert image_url(None, 300) is None
    # A notification loads its image on the phone: never unencrypted, never from Home
    # Assistant itself.
    assert image_url("http://img.example/a", 300) is None
    assert image_url("/local/a.png", 300) is None
    assert image_url("javascript:alert(1)", 300) is None
    assert image_url({"URL": "//img.example/a"}, 300) is None  # type: ignore[arg-type]


def _odd(**changes: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """A captured product with changed fields; mobile=… changes the mobile response."""
    remote = copy.deepcopy(REMOTE["9NJL0P4CT2NZ"])
    mobile = copy.deepcopy(MOBILE["9NJL0P4CT2NZ"])
    mobile.update(changes.pop("mobile", {}))
    remote.update(changes)
    return remote, mobile


def test_catalog_texts_on_one_line() -> None:
    """Control characters, breaks and turned text go; a title has at most 150 characters."""
    remote, mobile = _odd(
        ProductTitle="  Odd\r\n\tGame\u202e™  \x00",
        DeveloperName="Studio  Eins,\r\r\n Zwei",
        LocalizedCategories=["Shooter", "Shooter", " Action\n", 7, "", "x" * 80],
    )
    odd = parse_game("9TESTGAME001", remote, mobile)
    assert odd is not None
    assert odd.title == "Odd Game ™"
    assert odd.developer == "Studio Eins, Zwei"
    assert odd.genres == ["Shooter", "Action", "x" * 49 + "…"]

    remote, mobile = _odd(ProductTitle="A" * 400)
    long = parse_game("9TESTGAME002", remote, mobile)
    assert long is not None
    assert len(long.title) == TITLE_MAX
    assert long.title.endswith("…")

    # A title that is no text: the one of the mobile response, else no game.
    remote, mobile = _odd(ProductTitle=["Odd"], mobile={"ProductTitle": "Odd Game"})
    assert parse_game("9TESTGAME003", remote, mobile).title == "Odd Game"
    remote, mobile = _odd(ProductTitle={"de": "Odd"}, mobile={"ProductTitle": " \r\n"})
    assert parse_game("9TESTGAME004", remote, mobile) is None


def test_catalog_values_of_the_wrong_type() -> None:
    """A size or a rating as text is none; the game and the lists that hold it stay."""
    remote, mobile = _odd(
        DeveloperName=42,
        PublisherName={"name": "Odd"},
        LocalizedCategories="Shooter",
        Categories=None,
        AnonymousPrice={"MSRP": {"value": "9.99", "formattedValue": 9.99, "currencyCode": 1}},
        mobile={
            "ApproximateSizeInBytes": "12345",
            "ReviewScore": "4.5",
            "ReviewCount": True,
            "ProductType": ["Game"],
            "Categories": ["Rollenspiele"],
            "ContentRating": {"RatingValue": 18},
            "DeveloperName": "Odd Studio",
            "PublisherName": None,
        },
    )
    odd = parse_game("9TESTGAME001", remote, mobile)
    assert odd is not None
    assert odd.developer == "Odd Studio"
    assert odd.publisher is None
    assert odd.genres == ["Rollenspiele"]
    assert odd.size_bytes is None
    assert odd.rating is None
    assert odd.rating_count is None
    assert odd.price is None
    assert odd.price_formatted is None
    assert odd.currency is None
    assert odd.product_type is None
    assert odd.age_rating is None
    attribute = odd.as_attribute("de-DE")
    assert attribute["size_gb"] is None
    assert attribute["title"] == odd.title

    remote, mobile = _odd(mobile={"ApproximateSizeInBytes": float("inf"), "ReviewScore": 4})
    assert parse_game("9TESTGAME002", remote, mobile).size_bytes is None


def test_restored_values_of_the_wrong_type() -> None:
    """A game the store saved goes through the same checks."""
    stored = game("9NBFGKQLMV33").to_dict()
    restored = Game.from_dict({**stored, "size_bytes": "12345", "genres": "Action"})
    assert restored.size_bytes is None
    assert restored.genres == []
    assert restored.as_attribute("de-DE")["size_gb"] is None
    with pytest.raises(ValueError, match="no title"):
        Game.from_dict({**stored, "title": 7})
