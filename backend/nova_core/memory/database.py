"""SQLite persistence layer for Nova conversations, audit logs, and learned local context."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from nova_core.config import settings


class MemoryStore:
    """Thread-safe SQLite store for chat history, learned facts, custom commands, and audit trails."""

    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path or settings.db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    arguments_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS learned_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT NOT NULL UNIQUE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS custom_commands (
                    trigger_phrase TEXT PRIMARY KEY,
                    target_command TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS memory_bucket (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tag TEXT NOT NULL DEFAULT 'general',
                    content TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def add_message(self, session_id: str, role: str, content: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content),
            )

    def get_history(self, session_id: str, limit: int = 20) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content FROM messages
                WHERE session_id = ?
                ORDER BY id DESC LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]

    def add_fact(self, fact: str) -> None:
        clean = fact.strip()
        if not clean:
            return
        with self._connect() as conn:
            conn.execute("INSERT OR IGNORE INTO learned_facts (fact) VALUES (?)", (clean,))

    def get_facts(self, limit: int = 15) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT fact FROM learned_facts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [r["fact"] for r in rows]

    def add_custom_command(self, trigger_phrase: str, target_command: str) -> None:
        trig = trigger_phrase.strip().lower()
        cmd = target_command.strip()
        if not trig or not cmd:
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO custom_commands (trigger_phrase, target_command)
                VALUES (?, ?)
                ON CONFLICT(trigger_phrase) DO UPDATE SET target_command = excluded.target_command
                """,
                (trig, cmd),
            )

    def match_custom_command(self, user_text: str) -> str | None:
        lower = user_text.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT target_command FROM custom_commands WHERE trigger_phrase = ?",
                (lower,),
            ).fetchone()
        return row["target_command"] if row else None

    def add_note(self, content: str, tag: str = "general") -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO memory_bucket (tag, content) VALUES (?, ?)",
                (tag.strip() or "general", content.strip()),
            )
            return int(cur.lastrowid or 0)

    def list_notes(self, limit: int = 10) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, tag, content, created_at FROM memory_bucket ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def search_notes(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        like = f"%{query.strip()}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, tag, content, created_at FROM memory_bucket
                WHERE content LIKE ? OR tag LIKE ?
                ORDER BY id DESC LIMIT ?
                """,
                (like, like, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def log_tool_execution(
        self,
        session_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        result: dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (session_id, tool_name, arguments_json, result_json)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, tool_name, json.dumps(arguments), json.dumps(result)),
            )
