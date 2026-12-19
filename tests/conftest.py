"""Shared fixtures: a fake Game Pass catalog built from captured responses."""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
import pytest_socket
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.xbox_game_pass.api import (
    HYDRATION_REMOTE,
    GamePassClient,
    GamePassError,
)
from custom_components.xbox_game_pass.const import (
    CONF_CATALOG_DETAILS,
    CONF_INCLUDE_DLC,
    CONF_LANGUAGE,
    CONF_MARKET,
    CONF_PLATFORMS,
    CONF_SCAN_INTERVAL,
    CONF_WINDOW_WEEKS,
    DEFAULT_PLATFORMS,
    DOMAIN,
    SOURCE_PLATFORMS,
    TIER_ULTIMATE,
)
from custom_components.xbox_game_pass.tiers import Sigl, tier_lists


def sigl(platform: str, kind: str, tier: str = TIER_ULTIMATE) -> Sigl:
    """A list of a plan, as read when all its platforms are chosen."""
    return tier_lists(tier, list(SOURCE_PLATFORMS))[platform][kind]


def _key(list_or_key: Sigl | str) -> str:
    return list_or_key.key if isinstance(list_or_key, Sigl) else list_or_key


pytest_plugins = "pytest_homeassistant_custom_component"

FIXTURES = Path(__file__).parent / "fixtures"
NOW = "2026-12-18T12:00:00+00:00"

# On Windows the event loop needs an AF_INET socketpair, which the harness blocks.
# DNS stays blocked and all requests are mocked, so no real network is reached.
if sys.platform == "win32":
    pytest_socket._is_unix_socket = lambda family: True


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Make the custom integration loadable in every test."""
    return


@pytest.fixture(autouse=True)
def frozen_time(freezer):
    """The day the fixtures were captured."""
    freezer.move_to(NOW)
    return freezer


def load_fixture(name: str) -> Any:
    """Read a JSON fixture."""
    return json.loads((FIXTURES / name).read_text("utf-8"))


class FakeCatalog:
    """Answers like the Game Pass endpoints, from the captured fixtures."""

    def __init__(self) -> None:
        """Load the fixtures.

        The captured lists are those of Ultimate, keyed like Sigl.key. A list of
        another plan that a test did not fill is empty.
        """
        self.sigls: dict[str, list[dict[str, Any]]] = load_fixture("sigls.json")
        self.remote: dict[str, dict[str, Any]] = load_fixture("products_remote.json")["Products"]
        self.mobile: dict[str, dict[str, Any]] = load_fixture("products_mobile.json")["Products"]
        self.failing_lists: set[Sigl | str] = set()
        self.fail_products = False
        self.list_calls = 0
        self.requested: list[Sigl] = []
        self.product_calls = 0

    def ids(self, list_or_key: Sigl | str) -> list[str]:
        """Product ids of a list."""
        return [entry["id"] for entry in self.sigls.get(_key(list_or_key), [{}])[1:]]

    def set_ids(self, list_or_key: Sigl | str, ids: list[str]) -> None:
        """Replace the products of a list."""
        key = _key(list_or_key)
        header = self.sigls.get(key, [{"siglId": key.split("/")[0]}])[0]
        self.sigls[key] = [header, *({"id": i} for i in ids)]

    def add_product(self, product_id: str, like: str, **changes: Any) -> None:
        """Add a product, copied from another one, with changed fields."""
        remote = copy.deepcopy(self.remote[like])
        mobile = copy.deepcopy(self.mobile[like])
        remote_changes = changes.pop("remote", {})
        mobile_changes = changes.pop("mobile", {})
        for target in (remote, mobile):
            target.update(changes)
        remote.update(remote_changes)
        mobile.update(mobile_changes)
        self.remote[product_id] = remote
        self.mobile[product_id] = mobile

    async def get_list(self, _client: GamePassClient, sigl: Sigl) -> list[str]:
        """Fake of GamePassClient.async_get_list."""
        self.list_calls += 1
        self.requested.append(sigl)
        if sigl in self.failing_lists or sigl.key in self.failing_lists:
            raise GamePassError("list failed")
        return self.ids(sigl)

    async def get_products(
        self, _client: GamePassClient, ids: list[str], hydration: str
    ) -> dict[str, dict[str, Any]]:
        """Fake of GamePassClient.async_get_products."""
        self.product_calls += 1
        if self.fail_products:
            raise GamePassError("products failed")
        source = self.remote if hydration == HYDRATION_REMOTE else self.mobile
        return {pid: copy.deepcopy(source[pid]) for pid in ids if pid in source}


@pytest.fixture
def catalog() -> Generator[FakeCatalog]:
    """The fake catalog, patched into the client."""
    fake = FakeCatalog()
    with (
        patch.object(GamePassClient, "async_get_list", autospec=True, side_effect=fake.get_list),
        patch.object(
            GamePassClient, "async_get_products", autospec=True, side_effect=fake.get_products
        ),
    ):
        yield fake


def make_entry(**options: Any) -> MockConfigEntry:
    """A config entry for Germany, with default options."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Xbox Game Pass DE",
        unique_id="de_de-de",
        data={CONF_MARKET: "DE", CONF_LANGUAGE: "de-DE"},
        options={
            CONF_PLATFORMS: list(DEFAULT_PLATFORMS),
            CONF_WINDOW_WEEKS: 4,
            CONF_INCLUDE_DLC: False,
            CONF_SCAN_INTERVAL: 6,
            CONF_CATALOG_DETAILS: False,
            **options,
        },
    )


@pytest.fixture
def entry() -> MockConfigEntry:
    """A config entry with default options."""
    return make_entry()
