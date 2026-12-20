"""FastAPI & WebSocket server for Nova desktop HUD and remote mobile access."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Any, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from nova_core.config import settings
from nova_core.llm import NovaAgent
from nova_core.memory import MemoryStore
from nova_core.os_bridge import get_os_bridge
from nova_core.tools import registry
from nova_core.voice import (
    BackgroundVoiceListener,
    get_voice_presets,
    parse_wake_phrase,
    play_audio_native,
    synthesize_speech_bytes,
    transcribe_audio_bytes,
)
from nova_core.voice.tts import stop_native_audio


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


class ConfirmRequest(BaseModel):
    approved: bool


class SpeakRequest(BaseModel):
    text: str
    voice: str = "en-US-AndrewNeural"
    rate_percent: int = 0
    pitch_hz: int = 0


class VoiceConfigRequest(BaseModel):
    voice: str = "en-US-AndrewNeural"
    rate_percent: int = 0
    pitch_hz: int = 0
    tts_enabled: bool = True
    stt_language: str = "auto"


def verify_remote_token(authorization: Optional[str] = Header(default=None)) -> None:
    """Validate Bearer token for protected endpoints."""
    if settings.nova_env == "development" and authorization is None:
        return
    expected = f"Bearer {settings.nova_remote_token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing Nova auth token.")


def create_app(
    agent: Optional[NovaAgent] = None,
    memory: Optional[MemoryStore] = None,
    enable_voice_listener: bool = False,
) -> FastAPI:
    store = memory or MemoryStore()
    nova_agent = agent or NovaAgent(memory=store)
    ws_clients: set[WebSocket] = set()
    voice_lock = asyncio.Lock()
    voice_session_id = f"voice_{id(store)}"
    voice_prefs: dict[str, Any] = {
        "voice": "en-US-AndrewNeural",
        "rate_percent": 0,
        "pitch_hz": 0,
        "tts_enabled": True,
        "stt_language": "auto",
    }

    async def broadcast(payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for client in list(ws_clients):
            try:
                await client.send_json(payload)
            except Exception:
                dead.append(client)
        for client in dead:
            ws_clients.discard(client)

    async def speak_synced(
        text: str,
        response_payload: dict[str, Any],
    ) -> None:
        listener.set_speaking(True, last_reply=text)
        audio = b""
        if voice_prefs.get("tts_enabled", True):
            try:
                audio = await synthesize_speech_bytes(
                    text,
                    voice=voice_prefs["voice"],
                    rate_percent=voice_prefs["rate_percent"],
                    pitch_hz=voice_prefs["pitch_hz"],
                )
            except Exception as exc:
                print(f"[Nova Voice] TTS error: {exc!r}", flush=True)

        # Emit text + speaking state at the exact moment audio starts playing
        await broadcast(response_payload)
        if audio:
            await broadcast({"type": "state", "state": "speaking"})
            print(f"[Nova Voice] Speaking: {text!r}", flush=True)
            await asyncio.to_thread(play_audio_native, audio, True)
        listener.set_speaking(False, last_reply=text)
        await broadcast({"type": "state", "state": "listening"})

    async def process_voice_command(command: str) -> None:
        async with voice_lock:
            await broadcast({"type": "live_transcript", "text": ""})
            await broadcast({"type": "user_message", "content": command})
            await broadcast({"type": "state", "state": "thinking"})
            history = store.get_history(voice_session_id, limit=4)
            store.add_message(voice_session_id, "user", command)
            result = await nova_agent.run_turn(command, history=history, session_id=voice_session_id)
            store.add_message(voice_session_id, "assistant", result.reply)
            payload = {
                "type": "response",
                "source": "voice",
                "reply": result.reply,
                "tool_events": result.tool_events,
                "pending_confirmation": (
                    asdict(result.pending_confirmation) if result.pending_confirmation else None
                ),
            }
            await speak_synced(result.reply, payload)

    async def handle_wake(command: str) -> None:
        await broadcast({"type": "wake", "command": command})
        if command:
            await process_voice_command(command)
        else:
            reply = "Yes, I'm listening."
            payload = {
                "type": "response",
                "source": "voice",
                "reply": reply,
                "tool_events": [],
                "pending_confirmation": None,
            }
            await speak_synced(reply, payload)

    async def handle_partial(partial_text: str) -> None:
        await broadcast({"type": "live_transcript", "text": partial_text})

    async def handle_sleep() -> None:
        await broadcast({"type": "sleep"})
        await broadcast({"type": "state", "state": "idle"})

    listener = BackgroundVoiceListener(
        on_wake=handle_wake,
        on_command=process_voice_command,
        on_sleep=handle_sleep,
        on_partial=handle_partial,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if enable_voice_listener:
            listener.start(asyncio.get_running_loop())
        yield
        listener.stop()

    app = FastAPI(title="Nova AI Backend", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, Any]:
        bridge = get_os_bridge()
        return {
            "status": "ok",
            "platform": bridge.platform_name,
            "provider": settings.nova_llm_provider,
            "model": settings.nova_llm_model,
            "tools_count": len(registry.list_tools()),
        }

    @app.get("/api/system/stats", dependencies=[Depends(verify_remote_token)])
    def system_stats() -> dict[str, Any]:
        return asdict(get_os_bridge().get_system_stats())

    @app.get("/api/tools", dependencies=[Depends(verify_remote_token)])
    def list_tools() -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "risk": t.risk,
                "parameters": t.parameters,
            }
            for t in registry.list_tools()
        ]

    @app.post("/api/chat", dependencies=[Depends(verify_remote_token)])
    async def chat(req: ChatRequest) -> dict[str, Any]:
        history = store.get_history(req.session_id)
        store.add_message(req.session_id, "user", req.message)
        result = await nova_agent.run_turn(req.message, history=history, session_id=req.session_id)
        store.add_message(req.session_id, "assistant", result.reply)
        for ev in result.tool_events:
            store.log_tool_execution(req.session_id, ev["tool"], ev["args"], ev["result"])

        return {
            "reply": result.reply,
            "tool_events": result.tool_events,
            "pending_confirmation": (
                asdict(result.pending_confirmation) if result.pending_confirmation else None
            ),
        }

    @app.post("/api/confirm/{action_id}", dependencies=[Depends(verify_remote_token)])
    def confirm_action(action_id: str, req: ConfirmRequest) -> dict[str, Any]:
        return nova_agent.resolve_confirmation(action_id, req.approved)

    @app.post("/api/voice/transcribe", dependencies=[Depends(verify_remote_token)])
    async def voice_transcribe(
        file: UploadFile = File(...),
        require_wake: bool = False,
    ) -> dict[str, Any]:
        audio_bytes = await file.read()
        transcript = await transcribe_audio_bytes(audio_bytes, filename=file.filename or "audio.webm")
        if require_wake:
            triggered, command = parse_wake_phrase(transcript)
            return {
                "transcript": transcript,
                "wake_triggered": triggered,
                "command": command,
            }
        return {"transcript": transcript, "wake_triggered": True, "command": transcript}

    @app.get("/api/voice/voices", dependencies=[Depends(verify_remote_token)])
    def list_voices() -> list[dict[str, Any]]:
        return get_voice_presets()

    @app.post("/api/voice/speak", dependencies=[Depends(verify_remote_token)])
    async def voice_speak(req: SpeakRequest) -> Response:
        audio = await synthesize_speech_bytes(
            req.text,
            voice=req.voice,
            rate_percent=req.rate_percent,
            pitch_hz=req.pitch_hz,
        )
        return Response(content=audio, media_type="audio/mpeg")

    @app.get("/api/pairing/qr", dependencies=[Depends(verify_remote_token)])
    def pairing_info() -> dict[str, Any]:
        return {
            "host": f"http://{settings.nova_host}:{settings.nova_port}",
            "token": settings.nova_remote_token,
            "pairing_uri": f"nova://pair?host={settings.nova_host}:{settings.nova_port}&token={settings.nova_remote_token}",
        }

    @app.get("/api/voice/status", dependencies=[Depends(verify_remote_token)])
    def voice_status() -> dict[str, Any]:
        return {
            "enabled": listener.enabled,
            "awake": listener.awake,
            "last_pitch_hz": listener.last_pitch_hz,
            "config": voice_prefs,
        }

    @app.post("/api/voice/config", dependencies=[Depends(verify_remote_token)])
    def update_voice_config(req: VoiceConfigRequest) -> dict[str, Any]:
        voice_prefs.update(req.model_dump())
        listener.set_language(req.stt_language)
        return {"status": "ok", "config": voice_prefs}

    @app.post("/api/voice/toggle", dependencies=[Depends(verify_remote_token)])
    def voice_toggle(enabled: bool = True, awake: Optional[bool] = None) -> dict[str, Any]:
        listener.set_enabled(enabled)
        if awake is not None:
            listener.set_awake(awake)
        return {"enabled": listener.enabled, "awake": listener.awake}

    @app.post("/api/voice/stop", dependencies=[Depends(verify_remote_token)])
    async def voice_stop() -> dict[str, Any]:
        stop_native_audio()
        listener.set_speaking(False)
        await broadcast({"type": "state", "state": "idle"})
        return {"stopped": True}

    @app.websocket("/ws/chat")
    async def ws_chat(websocket: WebSocket) -> None:
        await websocket.accept()
        ws_clients.add(websocket)
        if listener.enabled:
            listener.set_awake(True)
        try:
            while True:
                payload = await websocket.receive_json()
                message = str(payload.get("message", "")).strip()
                session_id = str(payload.get("session_id", "default"))
                if not message:
                    continue

                await websocket.send_json({"type": "state", "state": "thinking"})
                history = store.get_history(session_id)
                store.add_message(session_id, "user", message)
                result = await nova_agent.run_turn(message, history=history, session_id=session_id)
                store.add_message(session_id, "assistant", result.reply)

                await websocket.send_json(
                    {
                        "type": "response",
                        "reply": result.reply,
                        "tool_events": result.tool_events,
                        "pending_confirmation": (
                            asdict(result.pending_confirmation)
                            if result.pending_confirmation
                            else None
                        ),
                    }
                )
                await websocket.send_json({"type": "state", "state": "idle"})
        except WebSocketDisconnect:
            ws_clients.discard(websocket)
            return


    return app


app = create_app(enable_voice_listener=True)
