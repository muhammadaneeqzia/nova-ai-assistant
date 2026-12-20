"""Pure-Python local NLU intent classifier (TF-IDF + cosine similarity, <1ms, zero API key)."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

_TOKEN_RE = re.compile(r"[a-z0-9]+")

# Built-in training corpus mapping natural English & Roman-Urdu phrases -> (tool_name, default_args)
TRAINING_CORPUS: list[tuple[str, str, dict[str, Any]]] = [
    # System Health
    ("check system health cpu ram battery disk", "get_system_health", {}),
    ("how is my computer laptop performance doing", "get_system_health", {}),
    ("battery percentage kitni hai laptop status", "get_system_health", {}),
    ("system resources usage batao", "get_system_health", {}),
    # Top Processes
    ("which apps are using the most ram memory", "get_top_processes", {"sort_by": "memory", "limit": 5}),
    ("what is slowing down my pc high memory usage", "get_top_processes", {"sort_by": "memory", "limit": 5}),
    ("hamari ram kahan kahan use ho rahi hai", "get_top_processes", {"sort_by": "memory", "limit": 5}),
    ("which process is eating cpu", "get_top_processes", {"sort_by": "cpu", "limit": 5}),
    # Running Apps
    ("show all open running applications", "list_running_applications", {}),
    ("what programs are currently open", "list_running_applications", {}),
    ("kaun kaun si apps khuli hui hain", "list_running_applications", {}),
    # Screenshot
    ("take a screenshot capture my screen", "capture_screen", {}),
    ("screen ki photo lo snapshot", "capture_screen", {}),
    # Network / IP
    ("what is my local ip address hostname wifi", "get_network_info", {}),
    ("mera ip address kya hai network details", "get_network_info", {}),
    # Git Status
    ("check git status branch modified files", "git_status_summary", {"repo_path": "."}),
    ("repo mein kya changes hain git", "git_status_summary", {"repo_path": "."}),
    # Password / UUID
    ("generate a strong random password", "generate_secret_or_uuid", {"kind": "password"}),
    ("create a new uuid identifier", "generate_secret_or_uuid", {"kind": "uuid"}),
    ("make a random api secret token", "generate_secret_or_uuid", {"kind": "token"}),
    # Lock Screen
    ("lock my computer screen display sleep", "lock_computer_screen", {}),
    ("laptop lock kar do", "lock_computer_screen", {}),
    # Volume
    ("mute system audio sound volume zero", "set_system_volume", {"level": 0}),
    ("turn volume up loud", "set_system_volume", {"level": 80}),
    ("turn volume down quiet", "set_system_volume", {"level": 25}),
]


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


class LocalIntentBrain:
    """Lightweight offline intent classifier trained in-memory in <2ms."""

    def __init__(self, corpus: list[tuple[str, str, dict[str, Any]]] | None = None) -> None:
        self._corpus = corpus or TRAINING_CORPUS
        self._idf: dict[str, float] = {}
        self._vectors: list[tuple[dict[str, float], str, dict[str, Any]]] = []
        self._train()

    def _train(self) -> None:
        docs = [_tokenize(text) for text, _, _ in self._corpus]
        n_docs = len(docs)
        df: Counter[str] = Counter()
        for tokens in docs:
            df.update(set(tokens))

        self._idf = {
            term: math.log((1 + n_docs) / (1 + count)) + 1.0
            for term, count in df.items()
        }
        self._vectors = []
        for tokens, (_, tool_name, args) in zip(docs, self._corpus):
            self._vectors.append((self._tfidf(tokens), tool_name, args))

    def _tfidf(self, tokens: list[str]) -> dict[str, float]:
        if not tokens:
            return {}
        tf = Counter(tokens)
        total = len(tokens)
        vec = {t: (c / total) * self._idf.get(t, 1.0) for t, c in tf.items() if t in self._idf}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm > 0:
            vec = {t: v / norm for t, v in vec.items()}
        return vec

    def predict(self, query: str, min_score: float = 0.34) -> tuple[str, dict[str, Any], float] | None:
        """Return (tool_name, args, confidence) if query matches a local skill."""
        q_vec = self._tfidf(_tokenize(query))
        if not q_vec:
            return None

        best_score = 0.0
        best_match: tuple[str, dict[str, Any]] | None = None
        for doc_vec, tool_name, args in self._vectors:
            score = sum(q_vec[t] * doc_vec.get(t, 0.0) for t in q_vec)
            if score > best_score:
                best_score = score
                best_match = (tool_name, args)

        if best_match and best_score >= min_score:
            return best_match[0], dict(best_match[1]), round(best_score, 3)
        return None
