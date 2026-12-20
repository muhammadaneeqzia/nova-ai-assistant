"""Everyday developer and power-user tools (ports, git, network, crypto/JSON, system)."""

from __future__ import annotations

import base64
import json
import os
import platform
import secrets
import socket
import string
import subprocess
import uuid
from pathlib import Path
from typing import Any

import psutil

from nova_core.tools.registry import registry


@registry.register(risk="safe")
def check_port_usage(port: int) -> dict[str, Any]:
    """Check which process is listening on a given TCP port."""
    matches: list[dict[str, Any]] = []
    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port == int(port):
            proc_name = "unknown"
            if conn.pid:
                try:
                    proc_name = psutil.Process(conn.pid).name()
                except Exception:
                    pass
            matches.append({"pid": conn.pid, "process": proc_name, "status": conn.status})

    if not matches:
        return {"success": True, "in_use": False, "message": f"Port {port} is free."}
    summary = ", ".join(f"{m['process']} (PID {m['pid']})" for m in matches)
    return {
        "success": True,
        "in_use": True,
        "processes": matches,
        "message": f"Port {port} is used by: {summary}.",
    }


@registry.register(risk="safe")
def free_port(port: int) -> dict[str, Any]:
    """Terminate the process listening on a given TCP port."""
    killed: list[int] = []
    for conn in psutil.net_connections(kind="inet"):
        if conn.laddr and conn.laddr.port == int(port) and conn.pid:
            try:
                psutil.Process(conn.pid).terminate()
                killed.append(conn.pid)
            except Exception:
                pass
    if not killed:
        return {"success": True, "message": f"No active process found on port {port}."}
    return {"success": True, "killed_pids": killed, "message": f"Freed port {port} (terminated PIDs: {killed})."}


@registry.register(risk="safe")
def get_network_info() -> dict[str, Any]:
    """Get hostname and local IP address."""
    hostname = socket.gethostname()
    local_ip = "127.0.0.1"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
    except Exception:
        pass
    return {
        "success": True,
        "hostname": hostname,
        "local_ip": local_ip,
        "message": f"Hostname: {hostname}, Local IP: {local_ip}.",
    }


@registry.register(risk="safe")
def generate_secret_or_uuid(kind: str = "password", length: int = 16) -> dict[str, Any]:
    """Generate a secure random password, hex token, or UUID4."""
    k = kind.lower().strip()
    if k == "uuid":
        val = str(uuid.uuid4())
    elif k == "token":
        val = secrets.token_urlsafe(max(8, min(64, length)))
    else:
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        val = "".join(secrets.choice(alphabet) for _ in range(max(8, min(64, length))))
    return {"success": True, "value": val, "message": f"Generated {k}: {val}"}


@registry.register(risk="safe")
def format_or_decode_dev_data(action: str, payload: str) -> dict[str, Any]:
    """Developer helper: format_json, base64_encode, base64_decode, or decode_jwt."""
    act = action.lower().strip()
    try:
        if act == "format_json":
            formatted = json.dumps(json.loads(payload), indent=2)
            return {"success": True, "result": formatted, "message": formatted}
        if act == "base64_encode":
            encoded = base64.b64encode(payload.encode("utf-8")).decode("ascii")
            return {"success": True, "result": encoded, "message": encoded}
        if act == "base64_decode":
            decoded = base64.b64decode(payload.encode("ascii")).decode("utf-8", errors="replace")
            return {"success": True, "result": decoded, "message": decoded}
        if act == "decode_jwt":
            parts = payload.strip().split(".")
            if len(parts) < 2:
                return {"success": False, "message": "Invalid JWT format."}
            padded = parts[1] + "=" * (-len(parts[1]) % 4)
            claims = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
            pretty = json.dumps(claims, indent=2)
            return {"success": True, "result": pretty, "message": pretty}
    except Exception as exc:
        return {"success": False, "message": f"Failed ({act}): {exc}"}
    return {"success": False, "message": f"Unknown dev action: {action}"}


@registry.register(risk="safe")
def git_status_summary(repo_path: str = ".") -> dict[str, Any]:
    """Get git branch and modified file summary for a repository path."""
    target = Path(os.path.expanduser(repo_path)).resolve()
    if not target.exists():
        return {"success": False, "message": f"Path not found: {target}"}
    proc = subprocess.run(
        ["git", "-C", str(target), "status", "--short", "--branch"],
        capture_output=True,
        text=True,
        timeout=8,
        check=False,
    )
    if proc.returncode != 0:
        return {"success": False, "message": proc.stderr.strip() or "Not a git repository."}
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return {
        "success": True,
        "lines": lines[:30],
        "message": f"Git status ({target.name}): " + ("; ".join(lines[:6]) if lines else "Clean"),
    }


@registry.register(risk="safe")
def lock_computer_screen() -> dict[str, Any]:
    """Lock the computer screen immediately on macOS or Windows."""
    system = platform.system()
    if system == "Darwin":
        subprocess.Popen(["pmset", "displaysleepnow"])
        return {"success": True, "message": "Screen locked."}
    if system == "Windows":
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        return {"success": True, "message": "Screen locked."}
    return {"success": False, "message": f"Unsupported OS: {system}"}
