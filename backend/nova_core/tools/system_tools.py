"""Built-in cross-platform OS tools exposed to the Nova agent."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from nova_core.os_bridge import get_os_bridge
from nova_core.tools.registry import registry


@registry.register(risk="safe")
def open_application(app_name: str) -> dict[str, Any]:
    """Open or focus an application by name on macOS or Windows."""
    res = get_os_bridge().open_app(app_name)
    return asdict(res)


@registry.register(risk="confirm")
def quit_application(app_name: str) -> dict[str, Any]:
    """Quit a running application by name."""
    res = get_os_bridge().quit_app(app_name)
    return asdict(res)


@registry.register(risk="safe")
def list_running_applications() -> dict[str, Any]:
    """List currently running user-facing applications."""
    res = get_os_bridge().list_running_apps()
    return asdict(res)


@registry.register(risk="safe")
def set_system_volume(level: int) -> dict[str, Any]:
    """Set system output volume between 0 and 100."""
    res = get_os_bridge().set_volume(level)
    return asdict(res)


@registry.register(risk="safe")
def search_user_files(query: str, limit: int = 10) -> dict[str, Any]:
    """Search files in the user's home directory."""
    res = get_os_bridge().search_files(query, limit=limit)
    return asdict(res)


@registry.register(risk="safe")
def copy_text_to_clipboard(text: str) -> dict[str, Any]:
    """Copy text to the system clipboard."""
    res = get_os_bridge().copy_to_clipboard(text)
    return asdict(res)


@registry.register(risk="safe")
def open_web_url(url: str) -> dict[str, Any]:
    """Open a URL in the default browser."""
    res = get_os_bridge().open_url(url)
    return asdict(res)


@registry.register(risk="safe")
def play_youtube(query: str) -> dict[str, Any]:
    """Search YouTube and directly open and autoplay the top matching video."""
    import re
    import urllib.parse
    import urllib.request

    encoded = urllib.parse.quote_plus(query.strip())
    search_url = f"https://www.youtube.com/results?search_query={encoded}"
    watch_url = search_url

    try:
        req = urllib.request.Request(
            search_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        match = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
        if match:
            watch_url = f"https://www.youtube.com/watch?v={match.group(1)}&autoplay=1"
    except Exception:
        pass

    res = get_os_bridge().open_url(watch_url)
    return {
        "success": res.success,
        "message": f"Playing '{query}' on YouTube." if res.success else res.message,
        "url": watch_url,
    }


@registry.register(risk="safe")
def capture_screen() -> dict[str, Any]:
    """Capture a screenshot of the primary display."""
    res = get_os_bridge().capture_screenshot()
    return asdict(res)


@registry.register(risk="confirm")
def type_text_in_active_window(text: str) -> dict[str, Any]:
    """Type text directly into the currently focused window."""
    res = get_os_bridge().type_text(text)
    return asdict(res)


@registry.register(risk="safe")
def get_system_health() -> dict[str, Any]:
    """Get CPU, memory, disk, and battery status."""
    stats = get_os_bridge().get_system_stats()
    return asdict(stats)


@registry.register(risk="confirm")
def move_files_to_trash(pattern: str = "Screenshot*", folder: str = "Desktop") -> dict[str, Any]:
    """Move matching files in a user folder (e.g. Desktop) to the OS Trash / Recycle Bin."""
    import platform
    import subprocess
    from pathlib import Path

    base_dir = Path.home() / folder
    if not base_dir.exists():
        return {"success": False, "message": f"Folder not found: {base_dir}"}

    matches = sorted(
        p for p in base_dir.iterdir()
        if p.is_file() and (
            p.name.lower().startswith(pattern.rstrip("*").lower())
            or pattern.lower().replace("*", "") in p.name.lower()
        )
    )
    if not matches:
        return {"success": True, "message": f"No matching files found in {folder}.", "deleted": []}

    system = platform.system()
    deleted: list[str] = []
    for path in matches:
        if system == "Darwin":
            safe = str(path).replace('"', '\\"')
            proc = subprocess.run(
                ["osascript", "-e", f'tell application "Finder" to delete POSIX file "{safe}"'],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                deleted.append(path.name)
        elif system == "Windows":
            safe = str(path).replace("'", "''")
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"Add-Type -AssemblyName Microsoft.VisualBasic; "
                    f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('{safe}','OnlyErrorDialogs','SendToRecycleBin')",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0:
                deleted.append(path.name)

    return {
        "success": len(deleted) > 0,
        "message": f"Moved {len(deleted)} file(s) to Trash: {', '.join(deleted)}." if deleted else "Could not move files to Trash.",
        "deleted": deleted,
    }


@registry.register(risk="safe")
def get_top_processes(sort_by: str = "memory", limit: int = 5) -> dict[str, Any]:
    """Get the top processes consuming RAM or CPU."""
    import psutil

    procs: list[dict[str, Any]] = []
    for p in psutil.process_iter(["pid", "name", "memory_info", "cpu_percent"]):
        try:
            info = p.info
            mem_mb = round((info["memory_info"].rss if info["memory_info"] else 0) / (1024 * 1024), 1)
            procs.append(
                {
                    "name": info["name"] or "unknown",
                    "memory_mb": mem_mb,
                    "cpu_percent": round(info["cpu_percent"] or 0.0, 1),
                }
            )
        except Exception:
            continue

    key = "cpu_percent" if sort_by == "cpu" else "memory_mb"
    top = sorted(procs, key=lambda x: x[key], reverse=True)[:limit]
    return {"success": True, "processes": top}
