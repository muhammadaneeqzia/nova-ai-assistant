"""Lightweight wake-word parser for 'Hey Nova' with phonetic tolerance."""

from __future__ import annotations

import re

_WAKE_PATTERN = re.compile(
    r"\b(?:(?:hey|hi|ok|okay|yo|a|eh)?\s*,?\s*(?:nova|noah|noha|noba)|innova|henova)\b[\s,.:!?]*(.*)$",
    re.IGNORECASE | re.DOTALL,
)
_REPEAT_WAKE_RE = re.compile(
    r"^(?:(?:hey|hi|ok|okay|yo|a|eh)?\s*,?\s*(?:nova|noah|noha|noba|innova|henova)[\s,.:!?]*)+$",
    re.IGNORECASE,
)


def parse_wake_phrase(transcript: str) -> tuple[bool, str]:
    """Check if transcript contains a 'Hey Nova' wake phrase (including repeated calls).

    Returns:
        (triggered, remaining_command)
    """
    match = _WAKE_PATTERN.search(transcript or "")
    if not match:
        return False, ""
    remainder = match.group(1).strip()
    if _REPEAT_WAKE_RE.match(remainder):
        remainder = ""
    return True, remainder
