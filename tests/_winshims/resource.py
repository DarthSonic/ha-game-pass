"""Windows-only shim for the Unix ``resource`` stdlib module.

``homeassistant.util.resource`` imports ``resource`` at top level and calls
``getrlimit``/``setrlimit`` only when HA actually raises its open-file-descriptor
limit at startup — never during component unit tests. On native Windows the module
does not exist, which breaks importing the HA test harness.

This shim provides the referenced names so the harness imports. Loaded via
``PYTHONPATH`` before pytest starts on Windows; ignored on Linux/CI (built-in wins).
See ``fcntl.py`` in this directory for the same pattern.

From the template ha-integration-template: change it there, not in a project.
"""

from __future__ import annotations

RLIMIT_NOFILE = 7
RLIM_INFINITY = -1


def getrlimit(resource_id):
    """Report a generous, fixed (soft, hard) limit so HA's check is a no-op."""
    return (1048576, 1048576)


def setrlimit(resource_id, limits):
    """No-op stand-in for ``resource.setrlimit``."""
    return None
