"""macOS (Darwin) implementation of OSBridge."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import psutil

from nova_core.os_bridge.base import ActionResult, OSBridge, SystemStats


class MacOSBridge(OSBridge):
    """Native macOS automation via AppleScript, open, mdfind, and screencapture."""

    @property
    def platform_name(self) -> str:
        return "macos"

    def _run_osascript(self, script: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def open_app(self, app_name: str) -> ActionResult:
        proc = subprocess.run(
            ["open", "-a", app_name],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0:
            return ActionResult(True, f"Opened {app_name}.", {"app": app_name})
        return ActionResult(False, proc.stderr.strip() or f"Could not open {app_name}.")

    def quit_app(self, app_name: str) -> ActionResult:
        safe_name = app_name.replace('"', '\\"')
        proc = self._run_osascript(f'tell application "{safe_name}" to quit')
        if proc.returncode == 0:
            return ActionResult(True, f"Quit {app_name}.", {"app": app_name})
        return ActionResult(False, proc.stderr.strip() or f"Could not quit {app_name}.")

    def list_running_apps(self) -> ActionResult:
        proc = self._run_osascript(
            'tell application "System Events" to get name of (processes where background only is false)'
        )
        if proc.returncode == 0:
            apps = [a.strip() for a in proc.stdout.split(",") if a.strip()]
            return ActionResult(True, f"Found {len(apps)} running apps.", {"apps": apps})
        return ActionResult(False, proc.stderr.strip() or "Failed to list running apps.")

    def set_volume(self, level: int) -> ActionResult:
        clamped = max(0, min(100, int(level)))
        proc = self._run_osascript(f"set volume output volume {clamped}")
        if proc.returncode == 0:
            return ActionResult(True, f"Volume set to {clamped}%.", {"volume": clamped})
        return ActionResult(False, proc.stderr.strip() or "Failed to set volume.")

    def search_files(self, query: str, limit: int = 10) -> ActionResult:
        proc = subprocess.run(
            ["mdfind", "-onlyin", str(Path.home()), query],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0:
            results = [line for line in proc.stdout.splitlines() if line.strip()][:limit]
            return ActionResult(True, f"Found {len(results)} files.", {"files": results})
        return ActionResult(False, proc.stderr.strip() or "Spotlight search failed.")

    def copy_to_clipboard(self, text: str) -> ActionResult:
        proc = subprocess.run(
            ["pbcopy"],
            input=text,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            return ActionResult(True, "Copied text to clipboard.")
        return ActionResult(False, "Failed to copy to clipboard.")

    def open_url(self, url: str) -> ActionResult:
        proc = subprocess.run(["open", url], capture_output=True, text=True, timeout=5, check=False)
        if proc.returncode == 0:
            return ActionResult(True, f"Opened {url}.", {"url": url})
        return ActionResult(False, proc.stderr.strip() or f"Failed to open {url}.")

    def capture_screenshot(self, output_path: Path | None = None) -> ActionResult:
        target = output_path or (Path.home() / ".nova" / "screenshots" / f"shot_{int(time.time())}.png")
        target.parent.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(
            ["screencapture", "-x", str(target)],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and target.exists():
            return ActionResult(True, "Screenshot captured.", {"path": str(target)})
        return ActionResult(False, proc.stderr.strip() or "Screenshot failed.")

    def type_text(self, text: str) -> ActionResult:
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        proc = self._run_osascript(
            f'tell application "System Events" to keystroke "{escaped}"'
        )
        if proc.returncode == 0:
            return ActionResult(True, "Typed text into active window.")
        return ActionResult(False, proc.stderr.strip() or "Failed to type text.")

    def get_system_stats(self) -> SystemStats:
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        battery = psutil.sensors_battery()
        return SystemStats(
            os_name="macOS",
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=mem.percent,
            memory_used_gb=round(mem.used / (1024**3), 2),
            memory_total_gb=round(mem.total / (1024**3), 2),
            disk_percent=disk.percent,
            battery_percent=round(battery.percent, 1) if battery else None,
            power_plugged=battery.power_plugged if battery else None,
        )
