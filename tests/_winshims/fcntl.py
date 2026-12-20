"""Windows-only shim for the Unix ``fcntl`` stdlib module.

Home Assistant is Linux-first; ``homeassistant.runner`` does a top-level
``import fcntl`` and uses ``fcntl.flock`` only for a single-instance file lock that
unit tests never reach. On native Windows ``fcntl`` does not exist, so importing the
HA test harness fails at collection time.

This shim provides the handful of names HA references, as no-ops, so the harness
imports. ``run_tests.ps1`` puts this directory on ``PYTHONPATH`` before pytest starts
on Windows. On Linux/CI it is never used — the real ``fcntl`` shadows it because it is
a built-in.

From the template ha-integration-template: change it there, not in a project.
"""

from __future__ import annotations

LOCK_SH = 1
LOCK_EX = 2
LOCK_NB = 4
LOCK_UN = 8


def flock(fd, operation):
    """No-op stand-in for ``fcntl.flock`` (single-instance lock is irrelevant here)."""
    return None


def fcntl(fd, cmd, arg=0):
    """No-op stand-in for ``fcntl.fcntl``."""
    return 0


def ioctl(fd, request, arg=0, mutate_flag=True):
    """No-op stand-in for ``fcntl.ioctl``."""
    return 0
