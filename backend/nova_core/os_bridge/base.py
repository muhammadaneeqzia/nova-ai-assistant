"""Abstract base interface and shared data models for OS Bridge."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ActionResult:
    """Standardized result returned by all OS bridge operations."""

    success: bool
    message: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemStats:
    """Snapshot of system resource utilization."""

    os_name: str
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_percent: float
    battery_percent: float | None = None
    power_plugged: bool | None = None


class OSBridge(ABC):
    """Cross-platform OS abstraction implemented per operating system."""

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Return normalized platform identifier ('macos' or 'windows')."""

    @abstractmethod
    def open_app(self, app_name: str) -> ActionResult:
        """Launch or focus an application by name."""

    @abstractmethod
    def quit_app(self, app_name: str) -> ActionResult:
        """Gracefully close an application by name."""

    @abstractmethod
    def list_running_apps(self) -> ActionResult:
        """Return a list of currently running user-facing applications."""

    @abstractmethod
    def set_volume(self, level: int) -> ActionResult:
        """Set system output volume (0-100)."""

    @abstractmethod
    def search_files(self, query: str, limit: int = 10) -> ActionResult:
        """Search user files matching query."""

    @abstractmethod
    def copy_to_clipboard(self, text: str) -> ActionResult:
        """Copy text to the system clipboard."""

    @abstractmethod
    def open_url(self, url: str) -> ActionResult:
        """Open a URL in the default web browser."""

    @abstractmethod
    def capture_screenshot(self, output_path: Path | None = None) -> ActionResult:
        """Capture the primary screen and return file path."""

    @abstractmethod
    def type_text(self, text: str) -> ActionResult:
        """Type text into the currently focused window."""

    @abstractmethod
    def get_system_stats(self) -> SystemStats:
        """Return CPU, memory, disk, and battery metrics."""
