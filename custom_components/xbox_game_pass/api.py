"""Client for the public Game Pass catalog endpoints."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable
from typing import Any

import aiohttp

from .tiers import PLATFORM_CONTEXT, Sigl

_LOGGER = logging.getLogger(__name__)

SIGL_URL = "https://catalog.gamepass.com/sigls/v3"
PRODUCTS_URL = "https://catalog.gamepass.com/products"
HYDRATION_REMOTE = "RemoteHighSapphire0"
HYDRATION_MOBILE = "MobileDetailsForConsole"

# Larger batches time out at Microsoft (HTTP 504 seen with 100 products).
BATCH_SIZE = 40
MAX_PARALLEL_BATCHES = 2
RETRIES = 3
TIMEOUT = aiohttp.ClientTimeout(total=45)
HEADERS = {"User-Agent": "HomeAssistant-XboxGamePass", "Accept": "application/json"}


class GamePassError(Exception):
    """The catalog could not be read."""


class GamePassMarketError(GamePassError):
    """The market has no Game Pass catalog of this kind."""


def market_language(market: str, language: str) -> str:
    """Microsoft's locale: a language with a region, like de-DE."""
    language = language.replace("_", "-")
    if "-" in language:
        lang, region = language.split("-", 1)
        return f"{lang.lower()}-{region.upper()}"
    return f"{language.lower()}-{market.upper()}"


class GamePassClient:
    """Reads catalog lists and product details."""

    def __init__(self, session: aiohttp.ClientSession, market: str, language: str) -> None:
        """Create a client for one market and language."""
        self._session = session
        self.market = market.upper()
        self.locale = market_language(market, language)

    async def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        last_error: Exception | None = None
        for attempt in range(RETRIES):
            try:
                async with self._session.request(
                    method, url, timeout=TIMEOUT, headers=HEADERS, **kwargs
                ) as response:
                    if response.status == 404:
                        raise GamePassMarketError(f"{url} returned 404")
                    if response.status >= 500 or response.status == 429:
                        last_error = GamePassError(f"{url} returned {response.status}")
                    else:
                        response.raise_for_status()
                        return await response.json(content_type=None)
            except GamePassMarketError:
                raise
            except (TimeoutError, aiohttp.ClientError, ValueError) as err:
                last_error = err
            if attempt < RETRIES - 1:
                await asyncio.sleep(2**attempt)
        raise GamePassError(str(last_error)) from last_error

    async def async_get_list(self, sigl: Sigl) -> list[str]:
        """Product ids of one catalog list, in Microsoft's order.

        Asked for like xbox.com does: for a platform and a plan, so that a plan's lists
        hold only its own games.
        """
        data = await self._request(
            "GET",
            SIGL_URL,
            params={
                "id": sigl.id,
                "language": self.locale.lower(),
                "market": self.market,
                "platformContext": PLATFORM_CONTEXT[sigl.platform],
                "subscriptionContext": sigl.subscription.lower(),
            },
        )
        if not isinstance(data, list):
            raise GamePassError(f"Unexpected list response for {sigl.key}")
        ids: list[str] = []
        for entry in data:
            if (
                isinstance(entry, dict)
                and isinstance(entry.get("id"), str)
                and entry["id"] not in ids
            ):
                ids.append(entry["id"])
        return ids

    async def async_get_products(
        self, product_ids: Iterable[str], hydration: str
    ) -> dict[str, dict[str, Any]]:
        """Details of products, fetched in small batches.

        A batch that fails is left out and logged, so one bad batch does not
        lose the others. The caller sees the missing ids and can try again.
        """
        ids = list(dict.fromkeys(product_ids))
        batches = [ids[i : i + BATCH_SIZE] for i in range(0, len(ids), BATCH_SIZE)]
        semaphore = asyncio.Semaphore(MAX_PARALLEL_BATCHES)
        result: dict[str, dict[str, Any]] = {}
        errors: list[Exception] = []

        async def fetch(batch: list[str]) -> None:
            async with semaphore:
                try:
                    data = await self._request(
                        "POST",
                        PRODUCTS_URL,
                        params={
                            "market": self.market,
                            "language": self.locale,
                            "hydration": hydration,
                        },
                        json={"Products": batch},
                    )
                except GamePassError as err:
                    errors.append(err)
                    return
            products = data.get("Products") if isinstance(data, dict) else None
            if isinstance(products, dict):
                result.update({pid: p for pid, p in products.items() if isinstance(p, dict)})

        await asyncio.gather(*(fetch(batch) for batch in batches))
        if errors:
            _LOGGER.debug(
                "%s of %s product batches failed: %s", len(errors), len(batches), errors[0]
            )
            if not result:
                raise GamePassError(str(errors[0]))
        return result
