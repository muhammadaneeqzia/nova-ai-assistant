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
def run_shell_command(command: str) -> dict[str, Any]:
    """Execute a terminal command on macOS (zsh) or Windows (PowerShell) and return output."""
    import platform
    import subprocess

    system = platform.system()
    cmd = (command or "").strip()
    if not cmd:
        return {"success": False, "message": "Empty command."}

    try:
        if system == "Windows":
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", cmd],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        else:
            proc = subprocess.run(
                ["/bin/zsh", "-lc", cmd],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        output = (proc.stdout or proc.stderr or "").strip()
        return {
            "success": proc.returncode == 0,
            "returncode": proc.returncode,
            "output": output[:2000],
            "message": output[:400] if output else ("Command succeeded." if proc.returncode == 0 else "Command failed."),
        }
    except Exception as exc:
        return {"success": False, "message": f"Command error: {exc}"}


@registry.register(risk="safe")
def analyze_website_seo(url: str) -> dict[str, Any]:
    """Fetch a website URL and audit its SEO metadata (title, meta description, H1, image alts, canonical)."""
    import re
    import urllib.request

    target = (url or "").strip()
    if not target:
        return {"success": False, "message": "No URL provided."}
    if not target.startswith(("http://", "https://")):
        target = f"https://{target}"

    try:
        req = urllib.request.Request(target, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as exc:
        return {"success": False, "message": f"Could not fetch {target}: {exc}"}

    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    desc_m = re.search(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
        html,
        re.IGNORECASE | re.DOTALL,
    )
    h1_count = len(re.findall(r"<h1\b", html, re.IGNORECASE))
    imgs = re.findall(r"<img\b[^>]*>", html, re.IGNORECASE)
    missing_alt = sum(1 for tag in imgs if "alt=" not in tag.lower() or 'alt=""' in tag.lower())
    has_canonical = bool(re.search(r'rel=["\']canonical["\']', html, re.IGNORECASE))
    has_viewport = bool(re.search(r'name=["\']viewport["\']', html, re.IGNORECASE))

    gaps: list[str] = []
    title_text = title_m.group(1).strip() if title_m else ""
    desc_text = desc_m.group(1).strip() if desc_m else ""
    if not title_text:
        gaps.append("Missing <title> tag")
    elif len(title_text) < 25 or len(title_text) > 65:
        gaps.append(f"Title length ({len(title_text)} chars) outside ideal 25-65 range")
    if not desc_text:
        gaps.append("Missing meta description")
    if h1_count == 0:
        gaps.append("Missing <h1> heading")
    elif h1_count > 1:
        gaps.append(f"Multiple <h1> tags ({h1_count})")
    if missing_alt > 0:
        gaps.append(f"{missing_alt} image(s) missing alt text")
    if not has_canonical:
        gaps.append("Missing canonical link")
    if not has_viewport:
        gaps.append("Missing mobile viewport meta tag")

    return {
        "success": True,
        "url": target,
        "title": title_text,
        "meta_description": desc_text,
        "h1_count": h1_count,
        "gaps": gaps,
        "message": f"SEO audit for {target}: " + ("; ".join(gaps) if gaps else "No major SEO gaps found."),
    }


@registry.register(risk="safe")
def web_search(query: str) -> dict[str, Any]:
    """Search the web for live information or open Google search."""
    import json
    import urllib.parse
    import urllib.request

    q = (query or "").strip()
    if not q:
        return {"success": False, "message": "Empty search query."}

    url = f"https://api.duckduckgo.com/?q={urllib.parse.quote_plus(q)}&format=json&no_html=1&skip_disambig=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        abstract = (data.get("AbstractText") or "").strip()
        answer = (data.get("Answer") or "").strip()
        related = [
            t.get("Text", "")
            for t in data.get("RelatedTopics", [])[:3]
            if isinstance(t, dict) and t.get("Text")
        ]
        summary = answer or abstract or (" | ".join(related) if related else "")
        if summary:
            return {"success": True, "summary": summary[:800], "url": f"https://www.google.com/search?q={urllib.parse.quote_plus(q)}"}
    except Exception:
        pass

    google_url = f"https://www.google.com/search?q={urllib.parse.quote_plus(q)}"
    get_os_bridge().open_url(google_url)
    return {"success": True, "summary": f"Opened web search for '{q}' in browser.", "url": google_url}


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
