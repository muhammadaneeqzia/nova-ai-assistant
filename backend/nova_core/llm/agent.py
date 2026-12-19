"""Nova Agent Orchestrator: local intent router + LLM tool-calling loop."""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from nova_core.config import settings
from nova_core.llm.base import LLMProvider
from nova_core.llm.gemini_provider import GeminiProvider
from nova_core.llm.openai_provider import OpenAIProvider
from nova_core.tools import registry

SYSTEM_PROMPT = (
    "You are Nova, a fast, intelligent, cross-platform AI desktop assistant for macOS and Windows. "
    "Use your registered tools whenever the user asks you to control apps, play YouTube videos, "
    "inspect system health, search or delete files, capture screenshots, or type into windows. "
    "Never instruct the user to perform file or OS actions manually when a tool exists. "
    "Keep replies short and conversational (1-2 sentences max, no markdown asterisks) so voice output is fast. "
    "If the user speaks Urdu or Hindi, reply in natural Urdu script (اردو); if English, reply in English."
)


@dataclass
class PendingConfirmation:
    """Represents a sensitive tool call awaiting user approval."""

    action_id: str
    tool_name: str
    arguments: dict[str, Any]
    session_id: str


@dataclass
class AgentTurnResult:
    """Outcome of a single user turn through the Nova agent."""

    reply: str
    tool_events: list[dict[str, Any]] = field(default_factory=list)
    pending_confirmation: PendingConfirmation | None = None


def build_provider() -> LLMProvider | None:
    """Instantiate the configured LLM provider if credentials are present."""
    provider = settings.nova_llm_provider
    if provider == "openai" and settings.openai_api_key:
        return OpenAIProvider(api_key=settings.openai_api_key, model=settings.nova_llm_model)
    if provider == "gemini" and settings.gemini_api_key:
        return GeminiProvider(api_key=settings.gemini_api_key, model=settings.nova_llm_model)
    if provider == "ollama":
        return OpenAIProvider(
            api_key="ollama",
            model=settings.nova_llm_model,
            base_url=settings.ollama_base_url,
        )
    return None


class NovaAgent:
    """Core orchestrator managing local intents, LLM tool-calling, and confirmation gates."""

    def __init__(self, provider: LLMProvider | None = None) -> None:
        self._provider = provider if provider is not None else build_provider()
        self._pending: dict[str, PendingConfirmation] = {}

    def _run_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool_def = registry.get(name)
        if not tool_def:
            return {"success": False, "message": f"Unknown tool: {name}"}
        return tool_def.func(**arguments)

    def _try_local_intent(self, user_message: str, session_id: str) -> AgentTurnResult | None:
        """Handle common OS and assistant tasks locally with zero LLM API key required."""
        text = user_message.strip()
        lower = text.lower()

        if re.search(r"\b(are you listening|you there|hello|hi nova|hey)\b", lower) and len(lower.split()) <= 6:
            return AgentTurnResult(reply="Yes, I'm here and listening. What would you like me to do?")

        if re.search(r"\b(what time|current time|time is it)\b", lower):
            now = datetime.now().strftime("%I:%M %p, %A %B %d")
            return AgentTurnResult(reply=f"It is currently {now}.")

        has_mem_or_cpu = bool(re.search(r"\b(ram|raim|memory|cpu|processor)\b", lower))
        has_where_or_use = bool(
            re.search(r"\b(where|which|what|top|kaha|kahan|kidhar|use|using|consuming|zyada|high|heavy|apps?|process(?:es)?)\b", lower)
        )
        if has_mem_or_cpu and has_where_or_use:
            sort_by = "cpu" if re.search(r"\b(cpu|processor)\b", lower) else "memory"
            res = self._run_tool("get_top_processes", {"sort_by": sort_by, "limit": 5})
            procs = res.get("processes", [])
            summary = ", ".join(
                f"{p['name']} ({p['memory_mb']} MB)" if sort_by == "memory" else f"{p['name']} ({p['cpu_percent']}%)"
                for p in procs
            )
            return AgentTurnResult(
                reply=f"Top {sort_by} usage: {summary}." if summary else "No process data available.",
                tool_events=[{"tool": "get_top_processes", "args": {"sort_by": sort_by}, "result": res}],
            )

        if re.search(r"\b(system health|system stats|cpu|ram|memory|battery|disk)\b", lower):
            res = self._run_tool("get_system_health", {})
            bat = f"{res['battery_percent']}%" if res.get("battery_percent") is not None else "AC"
            reply = (
                f"{res['os_name']} — CPU {res['cpu_percent']}%, "
                f"RAM {res['memory_percent']}% ({res['memory_used_gb']}/{res['memory_total_gb']} GB), "
                f"Disk {res['disk_percent']}%, Battery {bat}."
            )
            return AgentTurnResult(
                reply=reply,
                tool_events=[{"tool": "get_system_health", "args": {}, "result": res}],
            )

        if re.search(r"\b(list|running|open)\s+apps\b|\bwhat apps\b", lower):
            res = self._run_tool("list_running_applications", {})
            apps = res.get("apps", [])[:12]
            reply = f"Running apps: {', '.join(apps)}." if apps else res.get("message", "Done.")
            return AgentTurnResult(
                reply=reply,
                tool_events=[{"tool": "list_running_applications", "args": {}, "result": res}],
            )

        if re.search(r"\b(delete|remove|clean|trash|clear)\b.*\b(screenshot|screenshots|screen recording)\b|\b(screenshot|screenshots)\b.*\b(delete|remove|clean|trash|clear)\b", lower):
            args = {"pattern": "Screenshot*", "folder": "Desktop"}
            if settings.nova_require_confirmation:
                action_id = str(uuid.uuid4())
                pending = PendingConfirmation(
                    action_id=action_id,
                    tool_name="move_files_to_trash",
                    arguments=args,
                    session_id=session_id,
                )
                self._pending[action_id] = pending
                return AgentTurnResult(
                    reply="Approval required to move Desktop screenshots to Trash.",
                    pending_confirmation=pending,
                )
            res = self._run_tool("move_files_to_trash", args)
            return AgentTurnResult(
                reply=res.get("message", "Moved screenshots to Trash."),
                tool_events=[{"tool": "move_files_to_trash", "args": args, "result": res}],
            )

        if re.search(r"\b(screenshot|capture screen|take a screenshot)\b", lower):
            res = self._run_tool("capture_screen", {})
            return AgentTurnResult(
                reply=res.get("message", "Screenshot captured."),
                tool_events=[{"tool": "capture_screen", "args": {}, "result": res}],
            )

        vol_match = re.search(r"\b(?:set\s+)?volume(?:\s+to)?\s+(\d{1,3})\b", lower)
        if vol_match or "mute" in lower:
            level = 0 if "mute" in lower and not vol_match else int(vol_match.group(1))
            res = self._run_tool("set_system_volume", {"level": level})
            return AgentTurnResult(
                reply=res.get("message", f"Volume set to {level}%."),
                tool_events=[{"tool": "set_system_volume", "args": {"level": level}, "result": res}],
            )

        yt_match = re.search(
            r"(?:play|open|chalao|sunao|lagao)\s+(.+?)\s+(?:on\s+)?youtube\b|youtube\s+(?:pe|par|on)?\s*(?:play|open|chalao|lagao)?\s*(.+)",
            text,
            re.IGNORECASE,
        )
        if yt_match:
            song_query = (yt_match.group(1) or yt_match.group(2) or "").strip(" .!?")
            song_query = re.sub(r"\b(song|video|gaana|kar\s*do|please)\b", "", song_query, flags=re.IGNORECASE).strip()
            if song_query:
                res = self._run_tool("play_youtube", {"query": song_query})
                return AgentTurnResult(
                    reply=res.get("message", f"Playing {song_query} on YouTube."),
                    tool_events=[{"tool": "play_youtube", "args": {"query": song_query}, "result": res}],
                )

        url_match = re.search(r"\bopen\s+(https?://\S+|www\.\S+|[a-z0-9-]+\.(?:com|org|net|io|dev))\b", lower)
        if url_match:
            url = url_match.group(1)
            if not url.startswith("http"):
                url = f"https://{url}"
            res = self._run_tool("open_web_url", {"url": url})
            return AgentTurnResult(
                reply=res.get("message", f"Opened {url}."),
                tool_events=[{"tool": "open_web_url", "args": {"url": url}, "result": res}],
            )

        open_match = re.match(r"^(?:please\s+)?(?:open|launch|start)\s+(.+)$", text, re.IGNORECASE)
        if open_match:
            app_name = open_match.group(1).strip().rstrip(".!?")
            web_shortcuts = {
                "youtube": "https://www.youtube.com",
                "google": "https://www.google.com",
                "gmail": "https://mail.google.com",
                "github": "https://github.com",
                "chatgpt": "https://chatgpt.com",
                "whatsapp": "https://web.whatsapp.com",
            }
            if app_name.lower() in web_shortcuts:
                url = web_shortcuts[app_name.lower()]
                res = self._run_tool("open_web_url", {"url": url})
                return AgentTurnResult(
                    reply=res.get("message", f"Opened {app_name}."),
                    tool_events=[{"tool": "open_web_url", "args": {"url": url}, "result": res}],
                )
            res = self._run_tool("open_application", {"app_name": app_name})
            return AgentTurnResult(
                reply=res.get("message", f"Opened {app_name}."),
                tool_events=[{"tool": "open_application", "args": {"app_name": app_name}, "result": res}],
            )

        quit_match = re.match(r"^(?:please\s+)?(?:quit|close|exit)\s+(.+)$", text, re.IGNORECASE)
        if quit_match:
            app_name = quit_match.group(1).strip().rstrip(".!?")
            if settings.nova_require_confirmation:
                action_id = str(uuid.uuid4())
                pending = PendingConfirmation(
                    action_id=action_id,
                    tool_name="quit_application",
                    arguments={"app_name": app_name},
                    session_id=session_id,
                )
                self._pending[action_id] = pending
                return AgentTurnResult(
                    reply=f"Approval required to quit `{app_name}`.",
                    pending_confirmation=pending,
                )
            res = self._run_tool("quit_application", {"app_name": app_name})
            return AgentTurnResult(
                reply=res.get("message", f"Quit {app_name}."),
                tool_events=[{"tool": "quit_application", "args": {"app_name": app_name}, "result": res}],
            )

        search_match = re.match(r"^(?:search|find)\s+(?:my\s+)?(?:recent\s+)?files?\s*(?:for\s+)?(.+)?$", text, re.IGNORECASE)
        if search_match:
            query = (search_match.group(1) or "").strip() or "."
            res = self._run_tool("search_user_files", {"query": query, "limit": 8})
            files = res.get("files", [])
            reply = f"Found {len(files)} matching files." if files else "No matching files found."
            return AgentTurnResult(
                reply=reply,
                tool_events=[{"tool": "search_user_files", "args": {"query": query}, "result": res}],
            )

        if re.search(r"\b(what tools|what can you do|help)\b", lower):
            names = [t.name.replace("_", " ") for t in registry.list_tools()]
            return AgentTurnResult(reply=f"I can run: {', '.join(names)}.")

        return None

    async def run_turn(
        self,
        user_message: str,
        history: list[dict[str, Any]] | None = None,
        session_id: str = "default",
    ) -> AgentTurnResult:
        local_result = self._try_local_intent(user_message, session_id)
        if local_result is not None:
            return local_result

        if self._provider is None:
            return AgentTurnResult(
                reply=(
                    "I can open apps, check system health, take screenshots, adjust volume, and search files offline. "
                    "For open-ended AI chat, add OPENAI_API_KEY or GEMINI_API_KEY in nova/backend/.env."
                )
            )

        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        if history:
            messages.extend(history[-12:])
        messages.append({"role": "user", "content": user_message})

        tool_schemas = registry.openai_schemas()
        tool_events: list[dict[str, Any]] = []

        for _ in range(5):
            llm_res = await self._provider.generate(messages=messages, tools=tool_schemas)
            if not llm_res.tool_calls:
                return AgentTurnResult(reply=llm_res.content, tool_events=tool_events)

            for call in llm_res.tool_calls:
                tool_def = registry.get(call.name)
                if not tool_def:
                    result_payload = {"success": False, "message": f"Unknown tool: {call.name}"}
                elif tool_def.risk == "confirm" and settings.nova_require_confirmation:
                    action_id = str(uuid.uuid4())
                    pending = PendingConfirmation(
                        action_id=action_id,
                        tool_name=call.name,
                        arguments=call.arguments,
                        session_id=session_id,
                    )
                    self._pending[action_id] = pending
                    return AgentTurnResult(
                        reply=f"Approval required to run `{call.name}`.",
                        tool_events=tool_events,
                        pending_confirmation=pending,
                    )
                else:
                    result_payload = tool_def.func(**call.arguments)

                event = {"tool": call.name, "args": call.arguments, "result": result_payload}
                tool_events.append(event)
                messages.append(
                    {
                        "role": "assistant",
                        "content": f"Executed {call.name}: {json.dumps(result_payload)}",
                    }
                )

        return AgentTurnResult(
            reply="Completed requested actions.",
            tool_events=tool_events,
        )

    def resolve_confirmation(self, action_id: str, approved: bool) -> dict[str, Any]:
        """Execute or reject a pending sensitive action."""
        pending = self._pending.pop(action_id, None)
        if not pending:
            return {"success": False, "message": "Confirmation ID not found or expired."}
        if not approved:
            return {"success": True, "message": f"Cancelled `{pending.tool_name}`."}

        tool_def = registry.get(pending.tool_name)
        if not tool_def:
            return {"success": False, "message": f"Tool `{pending.tool_name}` not found."}
        return tool_def.func(**pending.arguments)
