"""Lightweight neural Text-to-Speech with 12 natural English Male/Female voices."""

from __future__ import annotations

import platform
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

VOICE_PRESETS: list[dict[str, str]] = [
    {"id": "en-US-AvaNeural", "label": "Ava", "gender": "Female", "accent": "US", "style": "Ultra-Natural & Warm"},
    {"id": "en-US-EmmaNeural", "label": "Emma", "gender": "Female", "accent": "US", "style": "Expressive & Clear"},
    {"id": "en-GB-SoniaNeural", "label": "Sonia", "gender": "Female", "accent": "UK", "style": "Crisp & Elegant"},
    {"id": "en-AU-NatashaNeural", "label": "Natasha", "gender": "Female", "accent": "AU", "style": "Bright & Smooth"},
    {"id": "en-US-AriaNeural", "label": "Aria", "gender": "Female", "accent": "US", "style": "Conversational"},
    {"id": "en-US-JennyNeural", "label": "Jenny", "gender": "Female", "accent": "US", "style": "Friendly & Natural"},
    {"id": "en-US-AndrewNeural", "label": "Andrew", "gender": "Male", "accent": "US", "style": "Ultra-Natural & Warm"},
    {"id": "en-US-BrianNeural", "label": "Brian", "gender": "Male", "accent": "US", "style": "Deep & Calm"},
    {"id": "en-GB-RyanNeural", "label": "Ryan", "gender": "Male", "accent": "UK", "style": "Jarvis-like British"},
    {"id": "en-AU-WilliamNeural", "label": "William", "gender": "Male", "accent": "AU", "style": "Natural & Relaxed"},
    {"id": "en-US-GuyNeural", "label": "Guy", "gender": "Male", "accent": "US", "style": "Confident & Crisp"},
    {"id": "en-US-ChristopherNeural", "label": "Christopher", "gender": "Male", "accent": "US", "style": "Deep & Steady"},
]

_URDU_SCRIPT_RE = re.compile(r"[\u0600-\u06FF]")
_ROMAN_URDU_RE = re.compile(
    r"\b(aap|aapke|main|hoon|kya|kar|sakta|nahi|hai|mein|karo|batao|hain|aur|hum)\b",
    re.IGNORECASE,
)
_MARKDOWN_NOISE_RE = re.compile(r"[*_`#]+")
_ACTIVE_PLAYER: subprocess.Popen[bytes] | None = None


def _pick_voice_for_text(text: str, preferred_voice: str) -> str:
    if _URDU_SCRIPT_RE.search(text or "") or len(_ROMAN_URDU_RE.findall(text or "")) >= 2:
        preset = next((v for v in VOICE_PRESETS if v["id"] == preferred_voice), None)
        is_female = preset and preset["gender"] == "Female"
        return "ur-PK-UzmaNeural" if is_female else "ur-PK-AsadNeural"
    return preferred_voice


def _format_rate(rate_percent: int) -> str:
    clamped = max(-50, min(50, int(rate_percent)))
    return f"{clamped:+d}%"


def _format_pitch(pitch_hz: int) -> str:
    clamped = max(-30, min(30, int(pitch_hz)))
    return f"{clamped:+d}Hz"


async def synthesize_speech_bytes(
    text: str,
    voice: str = "en-US-AndrewNeural",
    rate_percent: int = 0,
    pitch_hz: int = 0,
) -> bytes:
    """Generate natural MP3 speech bytes via edge-tts with custom voice, rate, and pitch."""
    clean_text = _MARKDOWN_NOISE_RE.sub("", (text or "")).strip()
    if not clean_text:
        return b""

    import edge_tts

    resolved_voice = _pick_voice_for_text(clean_text, voice)
    communicate = edge_tts.Communicate(
        clean_text[:1000],
        voice=resolved_voice,
        rate=_format_rate(rate_percent),
        pitch=_format_pitch(pitch_hz),
    )
    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)


def get_voice_presets() -> list[dict[str, Any]]:
    """Return the curated list of 12 Male/Female English neural voices."""
    return list(VOICE_PRESETS)


def stop_native_audio() -> None:
    """Stop any currently playing native TTS audio to prevent double-voice overlap."""
    global _ACTIVE_PLAYER
    if _ACTIVE_PLAYER and _ACTIVE_PLAYER.poll() is None:
        _ACTIVE_PLAYER.terminate()
    _ACTIVE_PLAYER = None


def play_audio_native(audio_bytes: bytes, wait: bool = False) -> None:
    """Play MP3 audio using built-in OS tools, stopping any previous playback first."""
    global _ACTIVE_PLAYER
    if not audio_bytes:
        return

    stop_native_audio()

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = Path(tmp.name)

    system = platform.system()
    if system == "Darwin":
        _ACTIVE_PLAYER = subprocess.Popen(["afplay", str(tmp_path)])
    elif system == "Windows":
        ps_cmd = (
            f"Add-Type -AssemblyName presentationCore; "
            f"$p = New-Object System.Windows.Media.MediaPlayer; "
            f"$p.Open('{tmp_path}'); $p.Play(); Start-Sleep -Seconds 6"
        )
        _ACTIVE_PLAYER = subprocess.Popen(["powershell", "-NoProfile", "-Command", ps_cmd])

    if wait and _ACTIVE_PLAYER is not None:
        _ACTIVE_PLAYER.wait()
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
