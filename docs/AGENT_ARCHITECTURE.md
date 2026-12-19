# Nova Agent Architecture Specification

## 1. Design Principles
- **Single-Responsibility Modules:** `os_bridge/` handles OS primitives, `tools/` exposes typed schemas, `llm/` orchestrates reasoning, `memory/` persists history & audit logs, and `server/` exposes REST + WebSocket APIs.
- **Zero-Compromise Cross-Platform:** Every OS capability implements `OSBridge` (`base.py`) with dedicated `MacOSBridge` (`macos.py`) and `WindowsBridge` (`windows.py`) drivers.
- **Safety-First Tool Execution:** Tools declare a `risk` tier (`safe`, `confirm`, `restricted`). Any `confirm`-tier action pauses the loop and emits a `PendingConfirmation` event to the HUD or Mobile PWA before executing.

## 2. Agent Execution Loop
1. User sends text or voice transcript via `/ws/chat` (Desktop HUD) or `/api/chat` (Mobile PWA).
2. `MemoryStore` loads recent session context from SQLite.
3. `NovaAgent` calls the configured `LLMProvider` (`OpenAIProvider`, `GeminiProvider`, or local `Ollama`) with auto-generated schemas from `ToolRegistry`.
4. If the model returns `ToolCall` items:
   - `safe` tools execute immediately and feed results back to the model.
   - `confirm` tools pause and request user approval via `/api/confirm/{action_id}`.
5. Final reply and tool audit logs are persisted to SQLite and streamed to the UI.
