"""Details of one game for the dashboard: parsing, websocket command, cache."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.xbox_game_pass.const import SIGL_IDS
from custom_components.xbox_game_pass.models import (
    FULL_DESCRIPTION_MAX,
    SCREENSHOTS_MAX,
    parse_media,
)

from .conftest import FakeCatalog
from .test_init import refresh, setup

SHOT = "//store-images.s-microsoft.com/image/apps.1.shot"
TRAILER = {
    "Caption": "Launch Trailer",
    "FormatURL": {
        "Hls": "https://cdn.trailers.xboxservices.com/a/b-AVS.m3u8?packagedStreaming=true",
        "Dash": "https://cdn.trailers.xboxservices.com/a/b-AVS.mpd",
    },
    "PreviewImageURL": "https://store-images.s-microsoft.com/image/apps.2.preview",
}


def test_parse_media() -> None:
    """Line breaks, https addresses, duplicates and limits."""
    media = parse_media(
        {
            "ProductDescription": "First line\r\n\r\nSecond line  ",
            "Screenshots": [
                {"URL": SHOT},
                {"URL": SHOT},
                {"URL": "http://insecure.example/shot"},
                *({"URI": f"https://store-images.s-microsoft.com/image/{n}"} for n in range(20)),
            ],
            "Trailers": [TRAILER, {"Caption": "no stream", "FormatURL": {"Hls": None}}],
        }
    )
    assert media.description == "First line\n\nSecond line"
    assert media.screenshots[0] == f"https:{SHOT}"
    assert len(media.screenshots) == SCREENSHOTS_MAX
    assert all(url.startswith("https://") for url in media.screenshots)
    assert media.trailers == [
        {
            "title": "Launch Trailer",
            "hls": TRAILER["FormatURL"]["Hls"],
            "preview": TRAILER["PreviewImageURL"],
        }
    ]

    long = parse_media({"ProductDescription": "x" * (FULL_DESCRIPTION_MAX + 50)})
    assert len(long.description) == FULL_DESCRIPTION_MAX
    assert long.description.endswith("…")
    assert parse_media(None).screenshots == []


async def test_game_details_websocket(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """The dashboard gets screenshots and the full text; a second open uses the cache."""
    catalog.add_product(
        "9TESTDETAIL1",
        like="9NJL0P4CT2NZ",
        ProductTitle="Detail Game",
        remote={
            "ProductDescription": "The whole story.\r\nWith a second line.",
            "Screenshots": [{"URL": SHOT}],
            "Trailers": [TRAILER],
        },
    )
    await setup(hass, entry)
    coming = SIGL_IDS["console"]["coming"]
    catalog.set_ids(coming, [*catalog.ids(coming), "9TESTDETAIL1"])
    await refresh(hass, entry)

    client = await hass_ws_client(hass)
    calls = catalog.product_calls
    await client.send_json_auto_id(
        {"type": "xbox_game_pass/game_details", "game_id": "9TESTDETAIL1"}
    )
    response = await client.receive_json()
    assert response["success"], response
    result = response["result"]
    assert result["title"] == "Detail Game"
    assert result["description"] == "The whole story.\nWith a second line."
    assert result["screenshots"] == [f"https:{SHOT}"]
    assert result["trailers"][0]["title"] == "Launch Trailer"
    assert result["url"].startswith("https://www.xbox.com/de-de/games/store/detail-game/")
    assert result["hero"].endswith("w=1920")
    assert result["complete"] is True
    assert catalog.product_calls == calls + 1

    await client.send_json_auto_id(
        {
            "type": "xbox_game_pass/game_details",
            "game_id": "9TESTDETAIL1",
            "entry_id": entry.entry_id,
        }
    )
    assert (await client.receive_json())["result"]["screenshots"] == [f"https:{SHOT}"]
    assert catalog.product_calls == calls + 1  # from the cache

    await client.send_json_auto_id(
        {"type": "xbox_game_pass/game_details", "game_id": "9UNKNOWN0000"}
    )
    response = await client.receive_json()
    assert not response["success"]
    assert response["error"]["code"] == "not_found"


async def test_game_details_without_answer(
    hass: HomeAssistant,
    catalog: FakeCatalog,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
) -> None:
    """When Microsoft does not answer, the known details come back, marked incomplete."""
    catalog.add_product(
        "9TESTDETAIL2",
        like="9NJL0P4CT2NZ",
        ProductTitle="Short Game",
        remote={"ProductDescriptionShort": "The short text."},
    )
    coming = SIGL_IDS["console"]["coming"]
    catalog.set_ids(coming, [*catalog.ids(coming), "9TESTDETAIL2"])
    await setup(hass, entry)
    catalog.fail_products = True
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": "xbox_game_pass/game_details", "game_id": "9TESTDETAIL2"}
    )
    response = await client.receive_json()
    assert response["success"], response
    result = response["result"]
    assert result["complete"] is False
    assert result["screenshots"] == []
    assert result["title"] == "Short Game"
    assert result["description"] == "The short text."  # known from the catalog
