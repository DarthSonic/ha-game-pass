"""Test setup shared by every project of the template ha-integration-template.

Change it in the template, not here. The fixtures of this project live in tests/common.py,
which is loaded as a plugin below.
"""

from __future__ import annotations

import sys

import pytest
import pytest_socket

pytest_plugins = ["pytest_homeassistant_custom_component", "tests.common"]

# The harness blocks sockets but allows Linux's AF_UNIX self-pipe of the event loop. On
# Windows the loop needs an AF_INET socketpair instead, which the guard rejects, so no loop
# could start. DNS stays blocked and requests are mocked, so no real network is reached.
if sys.platform == "win32":
    pytest_socket._is_unix_socket = lambda family: True


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Make the custom integration loadable in every test."""
    return
