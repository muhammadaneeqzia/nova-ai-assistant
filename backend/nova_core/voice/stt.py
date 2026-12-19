"""Cloud-offloaded Speech-to-Text with English & Urdu/Hindi support."""

from __future__ import annotations

import asyncio
import io
from nova_core.config import settings


def _recognize_google_wav(audio_bytes: bytes) -> str:
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
        audio = recognizer.record(source)
    try:
        return recognizer.recognize_google(audio, language="en-IN").strip()
    except sr.UnknownValueError:
        try:
            return recognizer.recognize_google(audio, language="ur-PK").strip()
        except Exception:
            return ""
    except Exception:
        return ""


async def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "audio.wav",
) -> str:
    """Transcribe English/Urdu speech bytes via OpenAI Whisper or Google Speech fallback."""
    if not audio_bytes:
        return ""

    if settings.openai_api_key:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        buf = io.BytesIO(audio_bytes)
        buf.name = filename
        result = await client.audio.transcriptions.create(
            model="whisper-1",
            file=buf,
        )
        return (result.text or "").strip()

    return await asyncio.to_thread(_recognize_google_wav, audio_bytes)
