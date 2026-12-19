"""Windows implementation of OSBridge."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import psutil

from nova_core.os_bridge.base import ActionResult, OSBridge, SystemStats


class WindowsBridge(OSBridge):
    """Native Windows automation via PowerShell, Win32, and cross-platform libs."""

    @property
    def platform_name(self) -> str:
        return "windows"

    def _run_powershell(self, command: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def open_app(self, app_name: str) -> ActionResult:
        safe = app_name.replace("'", "''")
        proc = self._run_powershell(f"Start-Process '{safe}'")
        if proc.returncode == 0:
            return ActionResult(True, f"Opened {app_name}.", {"app": app_name})
        return ActionResult(False, proc.stderr.strip() or f"Could not open {app_name}.")

    def quit_app(self, app_name: str) -> ActionResult:
        safe = app_name.replace("'", "''")
        proc = self._run_powershell(
            f"Get-Process -Name '*{safe}*' -ErrorAction SilentlyContinue | Stop-Process"
        )
        if proc.returncode == 0:
            return ActionResult(True, f"Closed {app_name}.", {"app": app_name})
        return ActionResult(False, proc.stderr.strip() or f"Could not close {app_name}.")

    def list_running_apps(self) -> ActionResult:
        proc = self._run_powershell(
            "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | Select-Object -ExpandProperty ProcessName"
        )
        if proc.returncode == 0:
            apps = sorted({line.strip() for line in proc.stdout.splitlines() if line.strip()})
            return ActionResult(True, f"Found {len(apps)} running apps.", {"apps": apps})
        return ActionResult(False, proc.stderr.strip() or "Failed to list running apps.")

    def set_volume(self, level: int) -> ActionResult:
        clamped = max(0, min(100, int(level)))
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(clamped / 100.0, None)
            return ActionResult(True, f"Volume set to {clamped}%.", {"volume": clamped})
        except Exception as exc:
            return ActionResult(False, f"Volume control requires pycaw on Windows: {exc}")

    def search_files(self, query: str, limit: int = 10) -> ActionResult:
        home = Path.home()
        matches: list[str] = []
        lower_q = query.lower()
        for path in home.rglob("*"):
            if lower_q in path.name.lower():
                matches.append(str(path))
                if len(matches) >= limit:
                    break
        return ActionResult(True, f"Found {len(matches)} files.", {"files": matches})

    def copy_to_clipboard(self, text: str) -> ActionResult:
        proc = subprocess.run(["clip"], input=text, text=True, timeout=5, check=False)
        if proc.returncode == 0:
            return ActionResult(True, "Copied text to clipboard.")
        return ActionResult(False, "Failed to copy to clipboard.")

    def open_url(self, url: str) -> ActionResult:
        proc = self._run_powershell(f"Start-Process '{url}'")
        if proc.returncode == 0:
            return ActionResult(True, f"Opened {url}.", {"url": url})
        return ActionResult(False, proc.stderr.strip() or f"Failed to open {url}.")

    def capture_screenshot(self, output_path: Path | None = None) -> ActionResult:
        try:
            import mss
            from mss.tools import to_png

            target = output_path or (Path.home() / ".nova" / "screenshots" / f"shot_{int(time.time())}.png")
            target.parent.mkdir(parents=True, exist_ok=True)
            with mss.mss() as sct:
                shot = sct.grab(sct.monitors[1])
                to_png(shot.rgb, shot.size, output=str(target))
            return ActionResult(True, "Screenshot captured.", {"path": str(target)})
        except Exception as exc:
            return ActionResult(False, f"Screenshot failed: {exc}")

    def type_text(self, text: str) -> ActionResult:
        try:
            from pynput.keyboard import Controller

            keyboard = Controller()
            keyboard.type(text)
            return ActionResult(True, "Typed text into active window.")
        except Exception as exc:
            return ActionResult(False, f"Failed to type text: {exc}")

    def get_system_stats(self) -> SystemStats:
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage("C:\\")
        battery = psutil.sensors_battery()
        return SystemStats(
            os_name="Windows",
            cpu_percent=psutil.cpu_percent(interval=0.1),
            memory_percent=mem.percent,
            memory_used_gb=round(mem.used / (1024**3), 2),
            memory_total_gb=round(mem.total / (1024**3), 2),
            disk_percent=disk.percent,
            battery_percent=round(battery.percent, 1) if battery else None,
            power_plugged=battery.power_plugged if battery else None,
        )
