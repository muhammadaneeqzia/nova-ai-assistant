"""OpenAI & OpenAI-compatible (Ollama/LM Studio) provider."""

from __future__ import annotations

import json
from typing import Any

from nova_core.llm.base import LLMProvider, LLMResponse, ToolCall


class OpenAIProvider(LLMProvider):
    """Adapter for OpenAI API and OpenAI-compatible local endpoints."""

    def __init__(self, api_key: str, model: str, base_url: str | None = None) -> None:
        from openai import AsyncOpenAI

        self._model = model
        self._client = AsyncOpenAI(api_key=api_key or "ollama", base_url=base_url)

    async def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        response = await self._client.chat.completions.create(**kwargs)
        choice = response.choices[0].message
        parsed_calls: list[ToolCall] = []

        if choice.tool_calls:
            for call in choice.tool_calls:
                args = json.loads(call.function.arguments or "{}")
                parsed_calls.append(
                    ToolCall(id=call.id, name=call.function.name, arguments=args)
                )

        return LLMResponse(content=choice.content or "", tool_calls=parsed_calls)
