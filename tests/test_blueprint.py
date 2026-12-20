"""The notification blueprint, run by Home Assistant's automation integration."""

from __future__ import annotations

import shutil
from collections.abc import Iterator
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.xbox_game_pass.const import (
    BLUEPRINT_SOURCE_URL,
    DOMAIN,
    ISSUE_BLUEPRINT_OUTDATED,
)

from .conftest import FakeCatalog, sigl
from .test_init import entity_id, refresh, setup
from .test_reminders import ARMATUS, arrive, client_for

ROOT = Path(__file__).parent.parent
BLUEPRINT = ROOT / "blueprints" / "automation" / "xbox_game_pass" / "game_pass_news.yaml"
BUNDLED = ROOT / "custom_components" / "xbox_game_pass" / "blueprints" / "game_pass_news.yaml"
# The blueprint of version 0.1, without reminders.
OLD_BLUEPRINT = Path(__file__).parent / "fixtures" / "game_pass_news_0_1.yaml"


def install_blueprint(
    hass: HomeAssistant, source: Path = BLUEPRINT, folder: str = "xbox_game_pass"
) -> str:
    """Put the blueprint where Home Assistant looks for it; returns its path there."""
    target = Path(hass.config.path("blueprints", "automation", folder))
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy(source, target / BLUEPRINT.name)
    return f"{folder}/{BLUEPRINT.name}"


def automation(path: str, **inputs: object) -> dict[str, object]:
    """An automation made from the blueprint."""
    return {"use_blueprint": {"path": path, "input": inputs}}


def test_bundled_blueprint_is_the_published_one() -> None:
    """The copy a repair writes is the blueprint users import."""
    published = BLUEPRINT.read_text("utf-8").replace("\r\n", "\n")
    assert BUNDLED.read_text("utf-8").replace("\r\n", "\n") == published


async def test_blueprint_sends_to_every_target(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A new console game reaches phone, TV, speaker, TTS and custom actions."""
    await setup(hass, entry)
    install_blueprint(hass)

    phone_entry = MockConfigEntry(domain="mobile_app", title="Test Phone")
    phone_entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone_entry.entry_id,
        identifiers={("mobile_app", "phone-1")},
        name="Test Phone",
    )
    phone_calls = async_mock_service(hass, "notify", "mobile_app_test_phone")
    tv_calls = async_mock_service(hass, "notify", "lg_webos_tv_living_room")
    speaker_calls = async_mock_service(hass, "notify", "alexa_media_kitchen")
    entity_calls = async_mock_service(hass, "notify", "send_message")
    tts_calls = async_mock_service(hass, "tts", "speak")
    custom_calls = async_mock_service(hass, "test", "custom")

    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "game_pass_news",
                "use_blueprint": {
                    "path": "xbox_game_pass/game_pass_news.yaml",
                    "input": {
                        "event_entities": [console_news],
                        "event_types": ["added", "leaving"],
                        "language": "de",
                        "notify_entities": ["notify.wall_panel"],
                        "mobile_devices": [phone.id],
                        "notify_services": ["lg_webos_tv_living_room"],
                        "speak_services": ["notify.alexa_media_kitchen"],
                        "tts_entity": "tts.speech",
                        "tts_media_players": ["media_player.kitchen"],
                        "extra_actions": [
                            {"action": "test.custom", "data": {"text": "{{ message_short }}"}}
                        ],
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()

    catalog.add_product(
        "9TESTGAME001",
        like="9NJL0P4CT2NZ",
        ProductTitle="Test Adventure",
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    new_list = sigl("console", "new")
    catalog.set_ids(new_list, ["9TESTGAME001", *catalog.ids(new_list)])
    await refresh(hass, entry)
    await hass.async_block_till_done()

    assert len(phone_calls) == 1
    phone_data = phone_calls[0].data
    assert phone_data["title"] == "Neu im Game Pass (Konsole)"
    assert phone_data["message"] == "Test Adventure"
    assert phone_data["data"]["url"].startswith("https://www.xbox.com/de-de/games/store/")
    assert phone_data["data"]["clickAction"] == phone_data["data"]["url"]
    assert phone_data["data"]["image"].startswith("https://store-images.s-microsoft.com/")
    assert phone_data["data"]["channel"] == "Game Pass"

    assert tv_calls[0].data == {"title": "Neu im Game Pass (Konsole)", "message": "Test Adventure"}
    assert speaker_calls[0].data == {
        "message": "Neu im Game Pass (Konsole): Test Adventure.",
        "data": {"type": "tts"},
    }
    assert entity_calls[0].data["entity_id"] == ["notify.wall_panel"]
    assert tts_calls[0].data["media_player_entity_id"] == ["media_player.kitchen"]
    assert tts_calls[0].data["message"] == "Neu im Game Pass (Konsole): Test Adventure."
    assert custom_calls[0].data == {"text": "Neu im Game Pass (Konsole): Test Adventure."}


async def test_blueprint_run_by_hand_sends_a_test(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """The Run action of the editor sends a test message to every chosen target."""
    await setup(hass, entry)
    install_blueprint(hass)
    tv_calls = async_mock_service(hass, "notify", "tv")
    speaker_calls = async_mock_service(hass, "notify", "speaker")
    persistent_calls = async_mock_service(hass, "persistent_notification", "create")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Game Pass news",
                "use_blueprint": {
                    "path": "xbox_game_pass/game_pass_news.yaml",
                    "input": {
                        "event_entities": [console_news],
                        "language": "de",
                        "notify_services": ["tv"],
                        "speak_services": ["speaker"],
                        "persistent": True,
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()
    for skip_condition in (True, False):
        tv_calls.clear()
        await hass.services.async_call(
            "automation",
            "trigger",
            {"entity_id": "automation.game_pass_news", "skip_condition": skip_condition},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert tv_calls[0].data == {
            "title": "Test der Game-Pass-Benachrichtigung",
            "message": "Hier kommen die Meldungen zu Game-Pass-Spielen an.",
        }
    assert speaker_calls[0].data["message"] == (
        "Test der Game-Pass-Benachrichtigung. Hier kommen die Meldungen zu Game-Pass-Spielen an."
    )
    assert persistent_calls[0].data["message"] == (
        "Hier kommen die Meldungen zu Game-Pass-Spielen an."
    )


async def test_persistent_notification_keeps_titles_as_text(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A title with a link or a tag of its own stays text in the Markdown of the list."""
    await setup(hass, entry)
    install_blueprint(hass)
    persistent_calls = async_mock_service(hass, "persistent_notification", "create")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "id": "game_pass_news",
                "use_blueprint": {
                    "path": "xbox_game_pass/game_pass_news.yaml",
                    "input": {
                        "event_entities": [console_news],
                        "event_types": ["added"],
                        "language": "en",
                        "persistent": True,
                    },
                },
            }
        },
    )
    await hass.async_block_till_done()

    catalog.add_product(
        "9TESTGAME001",
        like="9NJL0P4CT2NZ",
        ProductTitle="Odd [Win](https://evil.example) <img src=x> & Co",
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    new_list = sigl("console", "new")
    catalog.set_ids(new_list, ["9TESTGAME001", *catalog.ids(new_list)])
    await refresh(hass, entry)
    await hass.async_block_till_done()

    message = persistent_calls[0].data["message"]
    assert message.startswith(
        "- [Odd &#91;Win&#93;(https://evil.example) &lt;img src=x&gt; &amp; Co]"
        "(https://www.xbox.com/de-de/games/store/"
    )
    assert "<" not in message
    assert message.count("](") == 1


@pytest.mark.parametrize(
    ("language", "title"),
    [
        ("en", "Game Pass notification test"),
        ("fr", "Test de la notification Game Pass"),
        ("es", "Prueba de la notificación de Game Pass"),
        ("it", "Prova della notifica Game Pass"),
    ],
)
async def test_blueprint_test_in_each_language(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry, language: str, title: str
) -> None:
    """The test message of the Run action comes in the chosen language."""
    await setup(hass, entry)
    install_blueprint(hass)
    tv_calls = async_mock_service(hass, "notify", "tv")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Game Pass news",
                **automation(
                    "xbox_game_pass/game_pass_news.yaml",
                    event_entities=[console_news],
                    language=language,
                    notify_services=["tv"],
                ),
            }
        },
    )
    await hass.async_block_till_done()
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": "automation.game_pass_news"}, blocking=True
    )
    await hass.async_block_till_done()
    assert tv_calls[0].data["title"] == title


async def test_blueprint_leaving_in_french(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """A departure in French: its own title, date format and apostrophe."""
    await setup(hass, entry)
    install_blueprint(hass)
    tv_calls = async_mock_service(hass, "notify", "tv")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": automation(
                "xbox_game_pass/game_pass_news.yaml",
                event_entities=[console_news],
                event_types=["leaving"],
                language="fr",
                notify_services=["tv"],
            )
        },
    )
    await hass.async_block_till_done()

    # The same departure as in test_init.
    leaving = sigl("console", "leaving")
    catalog.set_ids(leaving, [*catalog.ids(leaving), "9N42SSSX2MTG"])
    catalog.remote["9N42SSSX2MTG"]["PassMetadataByPassProductId"]["CFQ7TTC0K6L8"]["ExitDateUTC"] = (
        "2027-01-15T10:00:00Z"
    )
    entry.runtime_data._fetched.clear()
    await refresh(hass, entry)
    await hass.async_block_till_done()

    assert len(tv_calls) == 1
    assert tv_calls[0].data["title"] == "Bientôt hors du Game Pass (Console)"
    assert "jusqu'au 15/01" in tv_calls[0].data["message"], tv_calls[0].data


async def test_blueprint_ignores_unselected_news(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Only the chosen kinds of news are sent; nothing else needs to be set."""
    await setup(hass, entry)
    install_blueprint(hass)
    calls = async_mock_service(hass, "notify", "tv")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "use_blueprint": {
                    "path": "xbox_game_pass/game_pass_news.yaml",
                    "input": {"event_entities": [console_news], "notify_services": ["tv"]},
                }
            }
        },
    )
    await hass.async_block_till_done()

    catalog.add_product(
        "9TESTGAME003",
        like="9NQPJ4M6SMDF",
        ProductTitle="Future Game",
        mobile={"ConsoleComingSoonDate": "2027-02-01T17:00:00Z"},
    )
    coming = sigl("console", "coming")
    catalog.set_ids(coming, [*catalog.ids(coming), "9TESTGAME003"])
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert calls == []

    # Many new games at once: the message lists the first five and counts the rest.
    new_list = sigl("console", "new")
    added = []
    for number in range(7):
        product = f"9TESTMANY{number:03}"
        catalog.add_product(
            product,
            like="9NJL0P4CT2NZ",
            ProductTitle=f"Game {number}",
            mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
        )
        added.append(product)
    catalog.set_ids(new_list, [*added, *catalog.ids(new_list)])
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert calls[0].data["title"] == "New on Game Pass (Console)"
    assert calls[0].data["message"] == "Game 0, Game 1, Game 2, Game 3, Game 4 and 2 more"


async def test_blueprint_reports_only_cloud_games(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """With "only cloud games" a game that has to be installed is left out."""
    await setup(hass, entry)
    install_blueprint(hass)
    calls = async_mock_service(hass, "notify", "tv")
    console_news = entity_id(hass, entry, "event", "console", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": automation(
                "xbox_game_pass/game_pass_news.yaml",
                event_entities=[console_news],
                notify_services=["tv"],
                cloud_only=True,
            )
        },
    )
    await hass.async_block_till_done()

    new_list = sigl("console", "new")
    # The game copied from streams in the cloud; the second one has to be installed.
    catalog.add_product(
        "9TESTCLOUD01",
        like="9NJL0P4CT2NZ",
        ProductTitle="Streamed",
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    catalog.add_product(
        "9TESTLOCAL01",
        like="9NJL0P4CT2NZ",
        ProductTitle="Installed",
        remote={"XCloudTitleId": None, "AvailablePlatforms": ["XboxOne", "XboxSeriesX"]},
        mobile={"ConsoleComingSoonDate": "2026-12-18T08:00:00Z"},
    )
    catalog.set_ids(new_list, ["9TESTLOCAL01", *catalog.ids(new_list)])
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert calls == []  # only a game to install: nothing to report

    catalog.set_ids(new_list, ["9TESTCLOUD01", *catalog.ids(new_list)])
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert [call.data["message"] for call in calls] == ["Streamed"]


async def test_blueprint_sends_reminders(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """A reminder reaches automations on 'all' and on its platform, once each."""
    await setup(hass, entry)
    path = install_blueprint(hass)
    all_calls = async_mock_service(hass, "notify", "tv_all")
    both_calls = async_mock_service(hass, "notify", "tv_both")
    off_calls = async_mock_service(hass, "notify", "tv_off")
    phone_entry = MockConfigEntry(domain="mobile_app", title="Phone")
    phone_entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(
        config_entry_id=phone_entry.entry_id, identifiers={("mobile_app", "p")}, name="Phone"
    )
    phone_calls = async_mock_service(hass, "notify", "mobile_app_phone")
    console = entity_id(hass, entry, "event", "console", "game_news")
    everything = entity_id(hass, entry, "event", "all", "game_news")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                # Made before reminders existed: the input is missing, reminders are on.
                automation(
                    path,
                    event_entities=[everything],
                    language="de",
                    notify_services=["tv_all"],
                    mobile_devices=[phone.id],
                ),
                automation(path, event_entities=[console, everything], notify_services=["tv_both"]),
                automation(
                    path, event_entities=[console], reminders=False, notify_services=["tv_off"]
                ),
            ]
        },
    )
    await hass.async_block_till_done()
    client = await client_for(hass, hass_ws_client)
    assert (await client.status())["listening"] == {"console": True, "pc": True, "ea_play": True}
    assert (await client.remind(ARMATUS, "console"))["success"]

    arrive(catalog, "console", ARMATUS)
    await refresh(hass, entry)
    await hass.async_block_till_done()

    assert [call.data for call in all_calls] == [
        {"title": "Erinnerung: jetzt im Game Pass (Konsole)", "message": "Armatus"}
    ]
    assert phone_calls[0].data["data"]["tag"] == f"xbox_game_pass_console_reminder_{ARMATUS}"
    assert [call.data for call in both_calls] == [
        {"title": "Reminder: now on Game Pass (Console)", "message": "Armatus"}
    ]
    assert off_calls == []


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    """Patches that end with the test."""
    with ExitStack() as patches:
        yield patches


async def test_old_blueprint_is_repaired(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    stack: ExitStack,
) -> None:
    """An automation of the old blueprint: hint, repair issue, fix, then reminders."""
    await setup(hass, entry)
    assert await async_setup_component(hass, "repairs", {})
    # Imported with the my.home-assistant.io link, it lands in the author's folder.
    path = install_blueprint(hass, OLD_BLUEPRINT, folder="DarthSonic")
    calls = async_mock_service(hass, "notify", "tv")
    console = entity_id(hass, entry, "event", "console", "game_news")
    config = {
        "automation": automation(
            path, event_entities=[console], event_types=["added"], notify_services=["tv"]
        )
    }
    # A reload reads configuration.yaml again; here it holds this automation.
    stack.enter_context(
        patch("homeassistant.config.load_yaml_config_file", autospec=True, return_value=config)
    )
    assert await async_setup_component(hass, "automation", config)
    await hass.async_block_till_done()
    client = await client_for(hass, hass_ws_client)
    assert await client.status() == {
        "listening": {"console": False, "pc": False, "ea_play": False},
        "watchlist": {"console": False, "pc": False, "ea_play": False},
        "watch_days": 3,
        "outdated": True,
    }

    # Any reload of automations checks the blueprints.
    await hass.services.async_call("automation", "reload", blocking=True)
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_BLUEPRINT_OUTDATED)
    assert issue is not None
    assert issue.is_fixable
    assert issue.translation_placeholders == {"paths": path}

    manager = repairs_flow_manager(hass)
    assert manager is not None
    result = await manager.async_init(DOMAIN, context={"issue_id": ISSUE_BLUEPRINT_OUTDATED})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {"paths": path}
    result = await manager.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    written = Path(hass.config.path("blueprints", "automation", path)).read_text("utf-8")
    assert "reminders:" in written
    # Still known as this blueprint: a later version can repair it again, and the
    # blueprint page can re-import it.
    assert f"source_url: {BLUEPRINT_SOURCE_URL}" in written
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_BLUEPRINT_OUTDATED) is None
    assert await client.status() == {
        "listening": {"console": True, "pc": False, "ea_play": False},
        "watchlist": {"console": True, "pc": False, "ea_play": False},
        "watch_days": 3,
        "outdated": False,
    }

    assert (await client.remind(ARMATUS, "console"))["success"]
    arrive(catalog, "console", ARMATUS)
    await refresh(hass, entry)
    await hass.async_block_till_done()
    assert [call.data for call in calls] == [
        {"title": "Reminder: now on Game Pass (Console)", "message": "Armatus"}
    ]


async def test_old_blueprint_is_found_at_startup(
    hass: HomeAssistant, catalog: FakeCatalog, entry: MockConfigEntry
) -> None:
    """Once Home Assistant has started, an old blueprint in use raises the repair issue."""
    hass.set_state(CoreState.starting)
    await setup(hass, entry)
    path = install_blueprint(hass, OLD_BLUEPRINT)
    console = entity_id(hass, entry, "event", "console", "game_news")
    config = {"automation": automation(path, event_entities=[console], event_types=["added"])}
    assert await async_setup_component(hass, "automation", config)
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_BLUEPRINT_OUTDATED) is None

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_BLUEPRINT_OUTDATED)
    assert issue is not None
    assert issue.translation_placeholders == {"paths": path}
