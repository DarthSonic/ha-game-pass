"""Parsing of captured catalog products."""

from __future__ import annotations

from datetime import UTC, datetime

from custom_components.xbox_game_pass.models import Game, image_url, parse_game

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


def test_round_trip_through_store() -> None:
    """A game survives being saved and restored."""
    house_flipper = game("9NBFGKQLMV33")
    assert Game.from_dict(house_flipper.to_dict()) == house_flipper


def test_without_title_is_skipped() -> None:
    """A product without a title is no game."""
    assert parse_game("X", {}, {}) is None


def test_image_url() -> None:
    """Protocol-relative URLs get https and a width."""
    assert image_url("//img.example/a", 300) == "https://img.example/a?w=300"
    assert image_url("https://img.example/a?x=1", 300) == "https://img.example/a?x=1&w=300"
    assert image_url(None, 300) is None
