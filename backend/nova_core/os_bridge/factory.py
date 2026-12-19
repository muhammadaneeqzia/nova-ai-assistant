"""Factory for selecting the appropriate OSBridge at runtime."""

from __future__ import annotations

import platform
from functools import lru_cache

from nova_core.os_bridge.base import OSBridge
from nova_core.os_bridge.macos import MacOSBridge
from nova_core.os_bridge.windows import WindowsBridge


@lru_cache(maxsize=1)
def get_os_bridge() -> OSBridge:
    """Return a cached OSBridge instance for the current operating system."""
    system = platform.system()
    if system == "Darwin":
        return MacOSBridge()
    if system == "Windows":
        return WindowsBridge()
    raise RuntimeError(f"Unsupported operating system: {system}")
