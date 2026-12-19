"""The HTTP client against mocked Game Pass endpoints."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.xbox_game_pass.api import (
    BATCH_SIZE,
    HYDRATION_REMOTE,
    PRODUCTS_URL,
    SIGL_URL,
    GamePassClient,
    GamePassError,
    GamePassMarketError,
    market_language,
)
from custom_components.xbox_game_pass.tiers import PASS_PC, PASS_PREMIUM, Sigl


@pytest.fixture(autouse=True)
def no_retry_wait():
    """Retries without waiting."""
    with patch("custom_components.xbox_game_pass.api.asyncio.sleep"):
        yield


def test_market_language() -> None:
    """A bare language gets the market as region."""
    assert market_language("DE", "de") == "de-DE"
    assert market_language("AT", "de-AT") == "de-AT"
    assert market_language("CH", "fr_ch") == "fr-CH"


async def test_list_ids(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """The first element is the list's description; ids keep their order, once each."""
    aioclient_mock.get(
        SIGL_URL,
        params={
            "id": "abc",
            "language": "de-de",
            "market": "DE",
            "platformContext": "ConsoleGen8;ConsoleGen9",
            "subscriptionContext": "cfq7ttc0p85b",
        },
        json=[{"siglId": "abc", "title": "Liste"}, {"id": "B"}, {"id": "A"}, {"id": "B"}],
    )
    client = GamePassClient(async_get_clientsession(hass), "de", "de")
    assert await client.async_get_list(Sigl("abc", "console", PASS_PREMIUM)) == ["B", "A"]
    assert SIGL_URL.endswith("/sigls/v3")


async def test_pc_list_context(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A PC list is asked for with the PC context, like xbox.com does."""
    aioclient_mock.get(SIGL_URL, json=[{"siglId": "abc"}, {"id": "A"}])
    client = GamePassClient(async_get_clientsession(hass), "DE", "de-DE")
    await client.async_get_list(Sigl("abc", "pc", PASS_PC))
    _, url, _, _ = aioclient_mock.mock_calls[0]
    assert url.query["platformContext"] == "pc"
    assert url.query["subscriptionContext"] == "cfq7ttc0kgq8"


async def test_missing_list_is_market_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A 404 means the market has no such list."""
    aioclient_mock.get(SIGL_URL, status=404)
    client = GamePassClient(async_get_clientsession(hass), "DE", "de-DE")
    with pytest.raises(GamePassMarketError):
        await client.async_get_list(Sigl("abc", "console", PASS_PREMIUM))


async def test_products_in_batches_with_retry(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Products are fetched in small batches; a 504 is tried again."""
    attempts: list[int] = []

    async def answer(method, url, data):
        attempts.append(len(data["Products"]))
        if len(attempts) == 1:
            return AiohttpClientMockResponse(method, url, status=504)
        return AiohttpClientMockResponse(
            method,
            url,
            json={"Products": {pid: {"ProductTitle": pid} for pid in data["Products"]}},
        )

    aioclient_mock.post(PRODUCTS_URL, side_effect=answer)
    client = GamePassClient(async_get_clientsession(hass), "DE", "de-DE")
    ids = [f"ID{i:03}" for i in range(BATCH_SIZE * 2 + 5)]
    products = await client.async_get_products(ids, HYDRATION_REMOTE)
    assert sorted(products) == ids
    assert len(attempts) == 4  # three batches, one of them twice
    _, url, body, _ = aioclient_mock.mock_calls[0]
    assert url.query["hydration"] == HYDRATION_REMOTE
    assert url.query["language"] == "de-DE"
    assert json.dumps(body)


async def test_all_batches_failing_raises(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without a single answer the call fails."""
    aioclient_mock.post(PRODUCTS_URL, status=500)
    client = GamePassClient(async_get_clientsession(hass), "DE", "de-DE")
    with pytest.raises(GamePassError):
        await client.async_get_products(["A"], HYDRATION_REMOTE)
