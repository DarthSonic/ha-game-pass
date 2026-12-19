"""Plans: their lists and dates, platforms, the cloud filter and Ubisoft+ Classics."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.xbox_game_pass.const import DOMAIN
from custom_components.xbox_game_pass.coordinator import STORE_VERSION
from custom_components.xbox_game_pass.tiers import LISTS_VERSION, PASS_PC, PASS_PREMIUM, Sigl

from .conftest import NOW, FakeCatalog, make_entry, sigl
from .test_init import entity_id, refresh, setup, state, titles

UBISOFT_LIST = "66ec875c-a391-44f5-9a54-a28bd6f976ce"


def with_pass(catalog: FakeCatalog, ids: list[str], pass_id: str, *, coming: bool = False):
    """The games among ids whose pass has started (or, with coming, starts later)."""
    found = []
    for gid in ids:
        passes = catalog.remote.get(gid, {}).get("PassMetadataByPassProductId") or {}
        entry = passes.get(pass_id, {}).get("EntryDateUTC")
        if entry is not None and (entry > NOW) == coming:
            found.append(gid)
    return found


def passes(**dates: dict[str, str]) -> dict[str, Any]:
    """Pass dates of a test product."""
    return {"PassMetadataByPassProductId": dates}


def device(hass: HomeAssistant, entry: MockConfigEntry, platform: str) -> dr.DeviceEntry | None:
    """The device of a platform of the entry."""
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{entry.entry_id}_{platform}"), entry.entry_id
    )


async def finish_catalog(entry: MockConfigEntry) -> None:
    """Wait for the details of the whole catalog."""
    task = entry.runtime_data._catalog_task
    if task is not None:
        await task


def fill_premium(catalog: FakeCatalog) -> None:
    """Lists of Premium as Microsoft would give them for the captured games."""
    for platform in ("console", "pc"):
        catalog.set_ids(
            sigl(platform, "catalog", "premium"),
            with_pass(catalog, catalog.ids(sigl(platform, "catalog")), PASS_PREMIUM),
        )
        catalog.set_ids(
            sigl(platform, "new", "premium"),
            with_pass(catalog, catalog.ids(sigl(platform, "new")), PASS_PREMIUM),
        )
        catalog.set_ids(
            sigl(platform, "coming", "premium"),
            with_pass(catalog, catalog.ids(sigl(platform, "catalog")), PASS_PREMIUM, coming=True),
        )


async def test_premium(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Premium shows its own games, dates and leaving games, without EA Play."""
    # Leaves Premium in three weeks and stays in Ultimate: in no list of leaving games.
    catalog.add_product(
        "9TESTPREMIUM",
        like="9P4NV23Q6QC2",
        ProductTitle="Moves Up",
        remote=passes(
            CFQ7TTC0K6L8={"EntryDateUTC": "2025-07-22T00:00:00Z"},
            CFQ7TTC0P85B={
                "EntryDateUTC": "2025-10-01T00:00:00Z",
                "ExitDateUTC": "2027-01-10T00:00:00Z",
            },
        ),
    )
    console_catalog = sigl("console", "catalog")
    catalog.set_ids(console_catalog, [*catalog.ids(console_catalog), "9TESTPREMIUM"])
    fill_premium(catalog)
    # The catalog is loaded for Premium also without the option.
    entry = make_entry(tier="premium", catalog_details=False)
    await setup(hass, entry)
    await finish_catalog(entry)
    await hass.async_block_till_done()

    assert Sigl("09a72c0d-c466-426a-9580-b78955d8173a", "console", PASS_PREMIUM) in (
        catalog.requested
    )
    registry = er.async_get(hass)
    unique_ids = {e.unique_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert f"{entry.entry_id}_console_new_games" in unique_ids
    assert f"{entry.entry_id}_ea_play_new_games" not in unique_ids  # no EA Play in Premium
    # Premium's PC games are not PC Game Pass.
    assert device(hass, entry, "pc").name == "Game Pass PC"
    assert device(hass, entry, "console").name == "Game Pass Console"

    new = state(hass, entry, "sensor", "console", "new_games")
    assert set(titles(new)) == {
        "DOOM Eternal: The Ancient Gods, Part Two",
        "DOOM Eternal: The Ancient Gods - Part One",
    }
    assert new.attributes["games"][0]["tiers"] == ["ultimate", "premium", "essential"]
    assert titles(state(hass, entry, "sensor", "console", "coming_soon")) == [
        "Nubby's Number Factory"
    ]
    # Arkheron leaves Ultimate but was never in Premium; "Moves Up" leaves only Premium.
    leaving = state(hass, entry, "sensor", "console", "leaving_soon")
    assert set(titles(leaving)) == {"House Flipper", "TRIALS of MANA", "Moves Up"}
    # Forza Horizon 6 and Fortnite are popular in Ultimate, not in Premium.
    popular = state(hass, entry, "sensor", "console", "popular")
    assert [g["title"] for g in popular.attributes["games"]] == [
        "Minecraft",
        "Schedule I (Spielvorschau)",
    ]
    assert state(hass, entry, "sensor", "console", "catalog_size").state == str(
        len(catalog.ids(sigl("console", "catalog", "premium")))
    )

    # The first check learned the catalog: no news about games already leaving.
    await refresh(hass, entry)
    assert state(hass, entry, "event", "console", "game_news").state == STATE_UNKNOWN

    # Later Absolum is announced to leave Premium.
    catalog.remote["9NR6NJ401NBS"]["PassMetadataByPassProductId"]["CFQ7TTC0P85B"]["ExitDateUTC"] = (
        "2027-01-12T00:00:00Z"
    )
    entry.runtime_data._fetched.clear()
    await refresh(hass, entry)
    await finish_catalog(entry)
    await refresh(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    assert event.attributes["event_type"] == "leaving"
    assert event.attributes["titles"] == ["Absolum"]


async def test_pc_game_pass(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """PC Game Pass reads PC lists of its pass, has EA Play on PC and no cloud."""
    for kind in ("catalog", "new", "coming", "popular"):
        ids = catalog.ids(sigl("pc", kind))
        if kind == "catalog":
            ids = with_pass(catalog, ids, PASS_PC)
        catalog.set_ids(sigl("pc", kind, "pc_game_pass"), ids)
    # EA Play games have their own PC ids, with dates of PC Game Pass only.
    catalog.add_product(
        "9TESTEAPC001",
        like="9N74KFV7253H",
        ProductTitle="EA on PC",
        remote=passes(CFQ7TTC0KGQ8={"EntryDateUTC": "2026-12-16T17:00:00Z"}),
    )
    ea_pc = sigl("ea_play", "catalog", "pc_game_pass")
    assert ea_pc.id == "1d33fbb9-b895-4732-a8ca-a55c8b99fa2c"
    catalog.set_ids(ea_pc, ["9TESTEAPC001"])

    entry = make_entry(tier="pc_game_pass", platforms=["pc", "ea_play"])
    await setup(hass, entry)
    assert catalog.requested
    assert all(s.platform == "pc" and s.subscription == PASS_PC for s in catalog.requested)

    assert titles(state(hass, entry, "sensor", "ea_play", "new_games")) == ["EA on PC"]
    new_pc = state(hass, entry, "sensor", "pc", "new_games")
    assert "BioShock: Legacy Edition" in titles(new_pc)
    assert all(game["cloud"] is False for game in new_pc.attributes["games"])

    assert device(hass, entry, "pc").name == "PC Game Pass"

    registry = er.async_get(hass)
    assert (
        registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_all_cloud_filter") is None
    )
    assert (
        registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_console_new_games")
        is None
    )


async def test_essential_without_coming_games(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Essential has few games; its list of coming games can be empty."""
    catalog.set_ids(
        sigl("console", "catalog", "essential"), ["9NJL0P4CT2NZ", "9P66MC9GR6F0", "9PDC9X7BKZR3"]
    )
    catalog.set_ids(sigl("console", "new", "essential"), ["9NJL0P4CT2NZ", "9P66MC9GR6F0"])
    entry = make_entry(tier="essential", platforms=["console"])
    await setup(hass, entry)
    assert state(hass, entry, "sensor", "console", "new_games").state == "2"
    assert state(hass, entry, "sensor", "console", "coming_soon").state == "0"
    # House Flipper leaves Ultimate, but is not an Essential game.
    assert state(hass, entry, "sensor", "console", "leaving_soon").state == "0"
    assert state(hass, entry, "sensor", "console", "popular").state == STATE_UNKNOWN


async def test_ubisoft_classics(hass: HomeAssistant, catalog: FakeCatalog) -> None:
    """Ubisoft+ Classics is a view of its own, built from the dates of its catalog."""
    catalog.add_product(
        "9TESTUBI0001",
        like="9NR6NJ401NBS",
        ProductTitle="Ubisoft Newcomer",
        remote=passes(CFQ7TTBZT8K1={"EntryDateUTC": "2026-12-16T00:00:00Z"}),
    )
    catalog.add_product(
        "9TESTUBI0002",
        like="9NR6NJ401NBS",
        ProductTitle="Ubisoft Farewell",
        remote=passes(
            CFQ7TTBZT8K1={
                "EntryDateUTC": "2025-10-01T00:00:00Z",
                "ExitDateUTC": "2027-01-15T00:00:00Z",
            }
        ),
    )
    ubisoft = sigl("ubisoft", "catalog")
    assert ubisoft == Sigl(UBISOFT_LIST, "console", "CFQ7TTC0KHS0")
    catalog.set_ids(ubisoft, ["9TESTUBI0001", "9TESTUBI0002"])

    entry = make_entry(platforms=["console", "pc", "ea_play", "ubisoft"])
    await setup(hass, entry)
    assert device(hass, entry, "ubisoft")
    assert titles(state(hass, entry, "sensor", "ubisoft", "new_games")) == ["Ubisoft Newcomer"]
    leaving = state(hass, entry, "sensor", "ubisoft", "leaving_soon")
    assert titles(leaving) == ["Ubisoft Farewell"]
    assert "Ubisoft Newcomer" in titles(state(hass, entry, "sensor", "all", "new_games"))
    assert state(hass, entry, "event", "ubisoft", "game_news").state == STATE_UNKNOWN

    catalog.add_product(
        "9TESTUBI0003",
        like="9NR6NJ401NBS",
        ProductTitle="Ubisoft Today",
        remote=passes(CFQ7TTBZT8K1={"EntryDateUTC": "2026-12-18T10:00:00Z"}),
    )
    catalog.set_ids(ubisoft, [*catalog.ids(ubisoft), "9TESTUBI0003"])
    await refresh(hass, entry)
    event = state(hass, entry, "event", "ubisoft", "game_news")
    assert event.attributes["event_type"] == "added"
    assert event.attributes["titles"] == ["Ubisoft Today"]


async def test_ubisoft_is_not_chosen_by_default(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Entries from before 0.3 get no news of Ubisoft+ Classics out of the blue."""
    await setup(hass, entry)
    assert entry.runtime_data.tier == "ultimate"
    assert not any(s.id == UBISOFT_LIST for s in catalog.requested)
    assert device(hass, entry, "ubisoft") is None


async def test_cloud_filter(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The switch limits the recommendations to games that stream from the cloud."""
    await setup(hass, entry)
    total = int(state(hass, entry, "sensor", "all", "recommendations").state)
    switch = entity_id(hass, entry, "switch", "all", "cloud_filter")
    await hass.services.async_call("switch", "turn_on", {"entity_id": switch}, blocking=True)
    recommendations = state(hass, entry, "sensor", "all", "recommendations")
    assert 0 < int(recommendations.state) < total
    assert all(game["cloud"] for game in recommendations.attributes["games"])
    assert recommendations.attributes["cloud_only"] is True
    await hass.services.async_call("switch", "turn_off", {"entity_id": switch}, blocking=True)
    assert int(state(hass, entry, "sensor", "all", "recommendations").state) == total


@pytest.mark.parametrize(
    ("signature", "announced"),
    [
        # As 0.2 saved it: platforms, window, add-ons.
        ([["console", "pc", "ea_play"], 4, False], False),
        # As this version saves it: lists version and plan first.
        ([LISTS_VERSION, "ultimate", ["console", "pc", "ea_play"], 4, False], True),
    ],
)
async def test_update_learns_the_new_lists_silently(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    hass_storage: dict[str, Any],
    signature: list[Any],
    announced: bool,
) -> None:
    """The lists of 0.3 hold games the old ones missed; they are no news."""
    entry = make_entry()
    new = sigl("console", "new")
    known = catalog.ids(new)
    catalog.add_product(
        "9TESTGAME007",
        like="9NJL0P4CT2NZ",
        ProductTitle="Missing Before",
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    catalog.set_ids(new, ["9TESTGAME007", *known])
    key = f"{DOMAIN}.{entry.entry_id}"
    hass_storage[key] = {
        "version": STORE_VERSION,
        "minor_version": 1,
        "key": key,
        "data": {"signature": signature, "known": {"console": {"new": known}}, "lists": {}},
    }
    await setup(hass, entry)
    event = state(hass, entry, "event", "console", "game_news")
    if announced:
        assert event.attributes["titles"] == ["Missing Before"]
    else:
        assert event.state == STATE_UNKNOWN


async def test_changing_the_plan_removes_what_it_lacks(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """After a change to PC Game Pass the console and the cloud filter are gone."""
    await setup(hass, entry)
    assert device(hass, entry, "console")
    entity_id(hass, entry, "switch", "all", "cloud_filter")

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, "tier": "pc_game_pass", "platforms": ["pc", "ea_play"]}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert device(hass, entry, "console") is None
    registry = er.async_get(hass)
    assert (
        registry.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_console_new_games")
        is None
    )
    assert (
        registry.async_get_entity_id("switch", DOMAIN, f"{entry.entry_id}_all_cloud_filter") is None
    )
    assert device(hass, entry, "pc")
