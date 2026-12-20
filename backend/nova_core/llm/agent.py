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
from nova_core.llm.local_brain import LocalIntentBrain
from nova_core.llm.openai_provider import OpenAIProvider
from nova_core.tools import registry

SYSTEM_PROMPT = (
    "You are Nova, a fast, multi-functional AI desktop assistant for macOS and Windows. "
    "You have full capabilities: opening/closing apps, running terminal/shell commands, playing YouTube videos directly, "
    "auditing website SEO, searching the web, managing a Memory Bucket (saving/searching notes & teachable commands), "
    "monitoring CPU/RAM/Disk/Battery & top processes, checking/freeing TCP ports, checking git status & network IP, "
    "generating passwords/UUIDs, formatting JSON/JWTs, taking screenshots, and cleaning Trash. "
    "Never tell the user to do tasks manually when a tool exists. "
    "Keep replies concise (1-2 sentences, no markdown asterisks). "
    "If the user speaks Urdu/Hindi, reply in simple, natural Urdu script (اردو) without awkward transliterated English words; if English, reply in English."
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

    def __init__(
        self,
        provider: LLMProvider | None = None,
        memory: Any | None = None,
    ) -> None:
        self._provider = provider if provider is not None else build_provider()
        self._memory = memory
        self._local_brain = LocalIntentBrain()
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

        if self._memory is not None:
            custom_target = self._memory.match_custom_command(text)
            if custom_target and custom_target.lower() != lower:
                return self._try_local_intent(custom_target, session_id)

            teach_match = re.match(
                r"^when\s+i\s+say\s+(.+?)\s*,\s*(?:do|run|execute)?\s*(.+)$",
                text,
                re.IGNORECASE,
            )
            if teach_match:
                trig = teach_match.group(1).strip().strip('"\'')
                cmd = teach_match.group(2).strip().strip('"\'')
                self._memory.add_custom_command(trig, cmd)
                return AgentTurnResult(
                    reply=f"Learned! Whenever you say '{trig}', I will run '{cmd}'."
                )

            rem_match = re.match(r"^(?:remember|note)\s+(?:that\s+)?(.+)$", text, re.IGNORECASE)
            if rem_match:
                fact = rem_match.group(1).strip()
                self._memory.add_fact(fact)
                return AgentTurnResult(reply=f"Got it, I'll remember: {fact}")

            if re.search(r"\b(what do you remember|my preferences|saved facts)\b", lower):
                facts = self._memory.get_facts()
                if facts:
                    return AgentTurnResult(reply="I remember: " + "; ".join(facts) + ".")
                return AgentTurnResult(reply="I haven't saved any personal facts yet.")

            note_match = re.match(r"^(?:save|add)\s+(?:a\s+)?note[:\s]+(.+)$", text, re.IGNORECASE)
            if note_match:
                note_text = note_match.group(1).strip()
                note_id = self._memory.add_note(note_text)
                return AgentTurnResult(reply=f"Saved note #{note_id} in your Memory Bucket.")

            if re.search(r"\b(show|list|my)\s+notes\b|\bmemory bucket\b", lower):
                notes = self._memory.list_notes(limit=8)
                if not notes:
                    return AgentTurnResult(reply="Your Memory Bucket is empty.")
                summary = " | ".join(f"#{n['id']}: {n['content']}" for n in notes)
                return AgentTurnResult(reply=f"Memory Bucket: {summary}")

            search_note_match = re.match(r"^search\s+notes?\s+(?:for\s+)?(.+)$", text, re.IGNORECASE)
            if search_note_match:
                q = search_note_match.group(1).strip()
                notes = self._memory.search_notes(q)
                if not notes:
                    return AgentTurnResult(reply=f"No notes found matching '{q}'.")
                summary = " | ".join(f"#{n['id']}: {n['content']}" for n in notes)
                return AgentTurnResult(reply=f"Matching notes: {summary}")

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
        if vol_match or "mute" in lower or re.search(r"\b(volume up|volume down|increase volume|decrease volume|louder|quieter)\b", lower):
            if "mute" in lower and not vol_match:
                level = 0
            elif vol_match:
                level = int(vol_match.group(1))
            elif "up" in lower or "increase" in lower or "louder" in lower:
                level = 80
            else:
                level = 25
            res = self._run_tool("set_system_volume", {"level": level})
            return AgentTurnResult(
                reply=res.get("message", f"Volume set to {level}%."),
                tool_events=[{"tool": "set_system_volume", "args": {"level": level}, "result": res}],
            )

        copy_match = re.match(r"^(?:copy|clipboard)\s+(.+)$", text, re.IGNORECASE)
        if copy_match:
            clip_text = copy_match.group(1).strip()
            res = self._run_tool("copy_text_to_clipboard", {"text": clip_text})
            return AgentTurnResult(
                reply=res.get("message", "Copied to clipboard."),
                tool_events=[{"tool": "copy_text_to_clipboard", "args": {"text": clip_text}, "result": res}],
            )

        type_match = re.match(r"^(?:type|write)\s+(.+)$", text, re.IGNORECASE)
        if type_match:
            typed = type_match.group(1).strip()
            res = self._run_tool("type_text_in_active_window", {"text": typed})
            return AgentTurnResult(
                reply=res.get("message", "Typed text."),
                tool_events=[{"tool": "type_text_in_active_window", "args": {"text": typed}, "result": res}],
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

        open_match = re.match(r"^(?:please\s+)?(?:open|launch|start|kholo)\s+(.+)$", text, re.IGNORECASE)
        if open_match:
            app_name = open_match.group(1).strip().rstrip(".!?")
            folder_shortcuts = {
                "downloads": "~/Downloads",
                "desktop": "~/Desktop",
                "documents": "~/Documents",
                "home": "~",
            }
            if app_name.lower() in folder_shortcuts:
                import os
                import subprocess
                target_path = os.path.expanduser(folder_shortcuts[app_name.lower()])
                if os.name == "nt":
                    subprocess.Popen(["explorer", target_path])
                else:
                    subprocess.Popen(["open", target_path])
                return AgentTurnResult(
                    reply=f"Opened {app_name} folder.",
                    tool_events=[{"tool": "open_application", "args": {"app_name": app_name}, "result": {"success": True}}],
                )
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

        port_kill_match = re.search(r"\b(?:kill|free|stop|close)\s+port\s+(\d{2,5})\b", lower)
        if port_kill_match:
            port = int(port_kill_match.group(1))
            res = self._run_tool("free_port", {"port": port})
            return AgentTurnResult(
                reply=res.get("message", f"Freed port {port}."),
                tool_events=[{"tool": "free_port", "args": {"port": port}, "result": res}],
            )

        port_check_match = re.search(r"\b(?:check|what(?:'s| is) on|who is using)\s+port\s+(\d{2,5})\b", lower)
        if port_check_match:
            port = int(port_check_match.group(1))
            res = self._run_tool("check_port_usage", {"port": port})
            return AgentTurnResult(
                reply=res.get("message", f"Checked port {port}."),
                tool_events=[{"tool": "check_port_usage", "args": {"port": port}, "result": res}],
            )

        if re.search(r"\b(what is my ip|my ip|network info|local ip)\b", lower):
            res = self._run_tool("get_network_info", {})
            return AgentTurnResult(
                reply=res.get("message", "Checked network."),
                tool_events=[{"tool": "get_network_info", "args": {}, "result": res}],
            )

        if re.search(r"\b(generate|create|make)\s+(?:a\s+)?(uuid|password|token)\b", lower):
            kind = "uuid" if "uuid" in lower else ("token" if "token" in lower else "password")
            res = self._run_tool("generate_secret_or_uuid", {"kind": kind})
            return AgentTurnResult(
                reply=res.get("message", f"Generated {kind}."),
                tool_events=[{"tool": "generate_secret_or_uuid", "args": {"kind": kind}, "result": res}],
            )

        if re.search(r"\block\s+(?:my\s+)?screen\b", lower):
            res = self._run_tool("lock_computer_screen", {})
            return AgentTurnResult(
                reply=res.get("message", "Screen locked."),
                tool_events=[{"tool": "lock_computer_screen", "args": {}, "result": res}],
            )

        if re.search(r"\bgit\s+status\b", lower):
            res = self._run_tool("git_status_summary", {"repo_path": "."})
            return AgentTurnResult(
                reply=res.get("message", "Checked git status."),
                tool_events=[{"tool": "git_status_summary", "args": {"repo_path": "."}, "result": res}],
            )

        if re.search(r"\b(what tools|what can you do|help|kya kya.*kar sakte)\b", lower):
            return AgentTurnResult(
                reply=(
                    "I can control apps, run shell commands, play YouTube, audit website SEO, search the web, "
                    "check CPU/RAM/ports/git/IP, generate passwords/UUIDs, save notes in your Memory Bucket, "
                    "take screenshots, and learn custom voice shortcuts."
                )
            )

        search_web_match = re.match(r"^(?:search\s+(?:web|google|online)\s+(?:for\s+)?|google\s+)(.+)$", text, re.IGNORECASE)
        if search_web_match:
            q = search_web_match.group(1).strip()
            res = self._run_tool("web_search", {"query": q})
            return AgentTurnResult(
                reply=res.get("summary", f"Searched for {q}."),
                tool_events=[{"tool": "web_search", "args": {"query": q}, "result": res}],
            )

        predicted = self._local_brain.predict(text)
        if predicted is not None:
            tool_name, args, _score = predicted
            res = self._run_tool(tool_name, args)
            reply = res.get("message") or json.dumps(res)
            if tool_name == "get_system_health":
                bat = f"{res['battery_percent']}%" if res.get("battery_percent") is not None else "AC"
                reply = (
                    f"{res['os_name']} — CPU {res['cpu_percent']}%, "
                    f"RAM {res['memory_percent']}%, Disk {res['disk_percent']}%, Battery {bat}."
                )
            elif tool_name == "get_top_processes":
                procs = res.get("processes", [])
                summary = ", ".join(f"{p['name']} ({p['memory_mb']} MB)" for p in procs)
                reply = f"Top memory usage: {summary}." if summary else reply
            return AgentTurnResult(
                reply=reply,
                tool_events=[{"tool": tool_name, "args": args, "result": res}],
            )

        return None

    async def run_turn(
        self,
        user_message: str,
        history: list[dict[str, Any]] | None = None,
        session_id: str = "default",
    ) -> AgentTurnResult:
        parts = [
            p.strip()
            for p in re.split(r"\s+(?:and|then|aur|phir)\s+", user_message, flags=re.IGNORECASE)
            if p.strip()
        ]
        if len(parts) > 1:
            local_parts = [self._try_local_intent(p, session_id) for p in parts]
            if all(r is not None and r.pending_confirmation is None for r in local_parts):
                combined_reply = " ".join(r.reply for r in local_parts if r)
                combined_events = [ev for r in local_parts if r for ev in r.tool_events]
                return AgentTurnResult(reply=combined_reply, tool_events=combined_events)
        else:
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

        prompt = SYSTEM_PROMPT
        if self._memory is not None:
            facts = self._memory.get_facts(limit=8)
            if facts:
                prompt += "\nUser context you learned: " + "; ".join(facts)

        messages: list[dict[str, Any]] = [{"role": "system", "content": prompt}]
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
