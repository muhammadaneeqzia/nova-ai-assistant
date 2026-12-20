"""Lightweight background microphone listener for 'Hey Nova' wake-word detection."""

from __future__ import annotations

import asyncio
import io
import logging
import threading
import time
import wave
from typing import Any, Awaitable, Callable

import numpy as np

from nova_core.voice.stt import transcribe_audio_bytes
from nova_core.voice.wake import parse_wake_phrase

logger = logging.getLogger("nova.voice")

SAMPLE_RATE = 16000
BLOCK_SECONDS = 0.25
MIN_SPEECH_THRESHOLD = 35.0
SILENCE_CHUNKS_TO_STOP = 2
MAX_RECORD_CHUNKS = 20


def _pcm_to_wav(frames: list[np.ndarray]) -> bytes:
    pcm = np.concatenate(frames, axis=0).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def estimate_speaker_pitch_hz(frames: list[np.ndarray]) -> float | None:
    """Estimate speaker fundamental frequency (F0 in Hz) using FFT peak in 75-320 Hz."""
    if not frames:
        return None
    samples = np.concatenate(frames, axis=0).astype(np.float32).flatten()
    if len(samples) < 1024:
        return None
    window = samples * np.hanning(len(samples))
    spectrum = np.abs(np.fft.rfft(window))
    freqs = np.fft.rfftfreq(len(window), d=1.0 / SAMPLE_RATE)
    mask = (freqs >= 75.0) & (freqs <= 320.0)
    if not np.any(mask):
        return None
    band_freqs = freqs[mask]
    band_mag = spectrum[mask]
    peak_idx = int(np.argmax(band_mag))
    return round(float(band_freqs[peak_idx]), 1)


class BackgroundVoiceListener:
    """Energy-gated background mic listener (<1% CPU in sleep mode)."""

    def __init__(
        self,
        on_wake: Callable[[str], Awaitable[None]],
        on_command: Callable[[str], Awaitable[None]],
        on_sleep: Callable[[], Awaitable[None]],
        on_partial: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self._on_wake = on_wake
        self._on_command = on_command
        self._on_sleep = on_sleep
        self._on_partial = on_partial
        self._enabled = True
        self._awake = False
        self._stt_language = "auto"
        self._last_pitch_hz: float | None = None
        self._muted_until: float = 0.0
        self._is_speaking: bool = False
        self._last_bot_reply: str = ""
        self._last_cmd_text: str = ""
        self._last_cmd_time: float = 0.0
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    @property
    def awake(self) -> bool:
        return self._awake

    @property
    def last_pitch_hz(self) -> float | None:
        return self._last_pitch_hz

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled

    def set_awake(self, awake: bool) -> None:
        self._awake = awake

    def set_language(self, language: str) -> None:
        self._stt_language = language or "auto"

    def mute_for(self, seconds: float) -> None:
        """Pause mic capture while Nova is speaking to prevent self-echo loops."""
        self._muted_until = max(self._muted_until, time.monotonic() + seconds)

    def set_speaking(self, speaking: bool, last_reply: str = "") -> None:
        """Hard-gate mic input while Nova is synthesizing or playing audio."""
        self._is_speaking = speaking
        if last_reply:
            self._last_bot_reply = last_reply.lower().strip()
        if not speaking:
            self._muted_until = time.monotonic() + 1.2

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._loop = loop
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def _dispatch(self, coro: Awaitable[Any]) -> None:
        if self._loop and self._loop.is_running():
            asyncio.run_coroutine_threadsafe(coro, self._loop)

    def _run_loop(self) -> None:
        try:
            import sounddevice as sd
        except Exception as exc:
            logger.warning("sounddevice unavailable: %s", exc)
            return

        block_size = int(SAMPLE_RATE * BLOCK_SECONDS)
        recording: list[np.ndarray] = []
        silent_chunks = 0
        threshold = MIN_SPEECH_THRESHOLD

        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="int16",
                blocksize=block_size,
            ) as stream:
                # Quick 0.5s ambient noise calibration
                ambient_samples: list[float] = []
                for _ in range(2):
                    d, _ = stream.read(block_size)
                    ambient_samples.append(float(np.abs(d).mean()))
                ambient = sum(ambient_samples) / max(1, len(ambient_samples))
                threshold = max(MIN_SPEECH_THRESHOLD, min(300.0, ambient * 1.8))
                print(f"[Nova Voice] Mic active (ambient={ambient:.1f}, threshold={threshold:.1f})", flush=True)

                while not self._stop_event.is_set():
                    data, _ = stream.read(block_size)
                    if not self._enabled or self._is_speaking or time.monotonic() < self._muted_until:
                        recording.clear()
                        silent_chunks = 0
                        continue

                    energy = float(np.abs(data).mean())
                    if energy >= threshold:
                        recording.append(data.copy())
                        silent_chunks = 0
                    elif recording:
                        recording.append(data.copy())
                        silent_chunks += 1

                    # Emit live partial transcript every ~1.0s (4 blocks) while speaking
                    if (
                        self._on_partial is not None
                        and len(recording) >= 4
                        and len(recording) % 4 == 0
                        and silent_chunks == 0
                        and self._loop
                        and self._loop.is_running()
                    ):
                        partial_wav = _pcm_to_wav(recording)
                        pfut = asyncio.run_coroutine_threadsafe(
                            transcribe_audio_bytes(partial_wav, "partial.wav"),
                            self._loop,
                        )
                        try:
                            ptext = pfut.result(timeout=3)
                            if ptext:
                                self._dispatch(self._on_partial(ptext))
                        except Exception:
                            pass

                    should_flush = bool(recording) and (
                        silent_chunks >= SILENCE_CHUNKS_TO_STOP
                        or len(recording) >= MAX_RECORD_CHUNKS
                    )
                    if not should_flush:
                        continue

                    pitch_hz = estimate_speaker_pitch_hz(recording)
                    if pitch_hz:
                        self._last_pitch_hz = pitch_hz
                    wav_bytes = _pcm_to_wav(recording)
                    recording.clear()
                    silent_chunks = 0

                    if self._loop and self._loop.is_running():
                        fut = asyncio.run_coroutine_threadsafe(
                            transcribe_audio_bytes(wav_bytes, "mic.wav"),
                            self._loop,
                        )
                        try:
                            transcript = fut.result(timeout=12)
                        except Exception as exc:
                            print(f"[Nova Voice] STT error: {exc!r}", flush=True)
                            transcript = ""

                        if not transcript:
                            continue

                        now = time.monotonic()
                        norm_t = transcript.lower().strip()
                        if self._last_bot_reply:
                            bot_words = set(self._last_bot_reply.split())
                            heard_words = set(norm_t.split())
                            overlap = len(bot_words & heard_words) / max(1, len(heard_words))
                            if overlap >= 0.5 or norm_t in self._last_bot_reply:
                                print(f"[Nova Voice] Ignored self-echo: {transcript!r}", flush=True)
                                continue
                        if norm_t == self._last_cmd_text and (now - self._last_cmd_time) < 4.0:
                            continue
                        self._last_cmd_text = norm_t
                        self._last_cmd_time = now

                        print(f"[Nova Voice] Heard: {transcript!r}", flush=True)
                        triggered, command = parse_wake_phrase(transcript)
                        if triggered:
                            print(f"[Nova Voice] Wake triggered! Command={command!r}", flush=True)
                            self._awake = True
                            self._dispatch(self._on_wake(command))
                        elif self._awake:
                            if transcript.lower().strip() in ("go to sleep", "sleep", "hide", "bye nova"):
                                self._awake = False
                                self._dispatch(self._on_sleep())
                            else:
                                self._dispatch(self._on_command(transcript))
        except Exception as exc:
            print(f"[Nova Voice] Listener stopped: {exc}", flush=True)
            return
