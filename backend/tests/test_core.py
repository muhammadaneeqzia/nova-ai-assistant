"""Core unit tests for Nova backend."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from nova_core.llm import LLMProvider, LLMResponse, NovaAgent, ToolCall
from nova_core.memory import MemoryStore
from nova_core.os_bridge import get_os_bridge
from nova_core.server.app import create_app
from nova_core.tools import registry


class MockProvider(LLMProvider):
    """Deterministic mock LLM for testing tool calling and confirmation gates."""

    def __init__(self, responses: list[LLMResponse]) -> None:
        self._responses = list(responses)

    async def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        return self._responses.pop(0)


def test_os_bridge_system_stats() -> None:
    bridge = get_os_bridge()
    stats = bridge.get_system_stats()
    assert stats.os_name in ("macOS", "Windows")
    assert stats.memory_total_gb > 0


def test_tool_registry_has_builtin_tools() -> None:
    names = {t.name for t in registry.list_tools()}
    assert "open_application" in names
    assert "get_system_health" in names
    assert "capture_screen" in names
    assert "run_shell_command" in names
    assert "web_search" in names


def test_confirmation_gate_blocks_sensitive_tool(tmp_path: Path) -> None:
    from nova_core.config import settings

    prev = settings.nova_require_confirmation
    settings.nova_require_confirmation = True
    try:
        provider = MockProvider(
            [
                LLMResponse(
                    content="",
                    tool_calls=[
                        ToolCall(
                            id="call_1",
                            name="quit_application",
                            arguments={"app_name": "Notes"},
                        )
                    ],
                )
            ]
        )
        agent = NovaAgent(provider=provider)
        memory = MemoryStore(db_path=tmp_path / "test.db")
        client = TestClient(create_app(agent=agent, memory=memory))

        res = client.post("/api/chat", json={"message": "Quit Notes", "session_id": "s1"})
        assert res.status_code == 200
        body = res.json()
        assert body["pending_confirmation"] is not None
        assert body["pending_confirmation"]["tool_name"] == "quit_application"

        action_id = body["pending_confirmation"]["action_id"]
        reject = client.post(f"/api/confirm/{action_id}", json={"approved": False})
        assert reject.status_code == 200
        assert reject.json()["success"] is True
    finally:
        settings.nova_require_confirmation = prev


def test_health_endpoint(tmp_path: Path) -> None:
    agent = NovaAgent(provider=MockProvider([]))
    memory = MemoryStore(db_path=tmp_path / "test.db")
    client = TestClient(create_app(agent=agent, memory=memory))

    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_wake_phrase_parser() -> None:
    from nova_core.voice import parse_wake_phrase

    triggered, cmd = parse_wake_phrase("Hey Nova, open Spotify")
    assert triggered is True
    assert cmd == "open Spotify"

    triggered_innova, cmd_innova = parse_wake_phrase("Innova are you listening me")
    assert triggered_innova is True
    assert cmd_innova == "are you listening me"

    triggered_noah, cmd_noah = parse_wake_phrase("Hey Noah")
    assert triggered_noah is True
    assert cmd_noah == ""

    triggered2, cmd2 = parse_wake_phrase("What is the weather?")
    assert triggered2 is False
    assert cmd2 == ""


def test_voice_presets_endpoint(tmp_path: Path) -> None:
    agent = NovaAgent(provider=MockProvider([]))
    memory = MemoryStore(db_path=tmp_path / "test.db")
    client = TestClient(create_app(agent=agent, memory=memory))

    res = client.get("/api/voice/voices")
    assert res.status_code == 200
    voices = res.json()
    assert len(voices) == 12
    genders = {v["gender"] for v in voices}
    assert genders == {"Male", "Female"}


def test_offline_local_intents_without_api_key(tmp_path: Path) -> None:
    agent = NovaAgent(provider=None)
    memory = MemoryStore(db_path=tmp_path / "test.db")
    client = TestClient(create_app(agent=agent, memory=memory))

    r1 = client.post("/api/chat", json={"message": "Check system health"})
    assert r1.status_code == 200
    assert "CPU" in r1.json()["reply"]

    r2 = client.post("/api/chat", json={"message": "What time is it?"})
    assert r2.status_code == 200
    assert "currently" in r2.json()["reply"]

    r3 = client.post("/api/chat", json={"message": "Where is my 56% RAM being used?"})
    assert r3.status_code == 200
    assert "Top memory usage" in r3.json()["reply"]

    r4 = client.post("/api/chat", json={"message": "hamari ram kaha kaha use ho rhi"})
    assert r4.status_code == 200
    assert "Top memory usage" in r4.json()["reply"]

    r5 = client.post("/api/chat", json={"message": "delete screenshots on my desktop"})
    assert r5.status_code == 200
    assert r5.json()["reply"]


def test_local_memory_and_teachable_commands(tmp_path: Path) -> None:
    memory = MemoryStore(db_path=tmp_path / "mem.db")
    agent = NovaAgent(provider=None, memory=memory)
    client = TestClient(create_app(agent=agent, memory=memory))

    t1 = client.post("/api/chat", json={"message": "Remember my favorite editor is VS Code"})
    assert t1.status_code == 200
    assert "remember" in t1.json()["reply"].lower()

    t2 = client.post("/api/chat", json={"message": "When I say morning check, check system health"})
    assert t2.status_code == 200
    assert "Learned" in t2.json()["reply"]

    t3 = client.post("/api/chat", json={"message": "morning check"})
    assert t3.status_code == 200
    assert "CPU" in t3.json()["reply"]

    t4 = client.post("/api/chat", json={"message": "Save note: deploy command is npm run build"})
    assert t4.status_code == 200
    assert "Memory Bucket" in t4.json()["reply"]

    t5 = client.post("/api/chat", json={"message": "Show my notes"})
    assert t5.status_code == 200
    assert "npm run build" in t5.json()["reply"]

    t6 = client.post("/api/chat", json={"message": "Generate a uuid"})
    assert t6.status_code == 200
    assert "Generated uuid" in t6.json()["reply"]

    t7 = client.post("/api/chat", json={"message": "What is my ip?"})
    assert t7.status_code == 200
    assert "Local IP" in t7.json()["reply"]

    # Paraphrased natural query handled by TF-IDF LocalIntentBrain (no regex match)
    t8 = client.post("/api/chat", json={"message": "what is slowing down my pc"})
    assert t8.status_code == 200
    assert "Top memory usage" in t8.json()["reply"]
