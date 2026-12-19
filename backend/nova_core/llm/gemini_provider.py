"""Google Gemini provider using google-genai SDK."""

from __future__ import annotations

import uuid
from typing import Any

from nova_core.llm.base import LLMProvider, LLMResponse, ToolCall


class GeminiProvider(LLMProvider):
    """Adapter for Google Gemini models with function calling."""

    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        from google import genai

        self._model = model
        self._client = genai.Client(api_key=api_key)

    async def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResponse:
        from google.genai import types

        system_instruction = None
        contents: list[str] = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                system_instruction = content
            else:
                contents.append(f"{role.upper()}: {content}")

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
        )
        if tools:
            declarations = [
                types.FunctionDeclaration(
                    name=t["function"]["name"],
                    description=t["function"]["description"],
                    parameters=t["function"]["parameters"],
                )
                for t in tools
            ]
            config.tools = [types.Tool(function_declarations=declarations)]

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents="\n".join(contents),
            config=config,
        )

        parsed_calls: list[ToolCall] = []
        if response.function_calls:
            for fc in response.function_calls:
                parsed_calls.append(
                    ToolCall(
                        id=str(uuid.uuid4()),
                        name=fc.name,
                        arguments=dict(fc.args or {}),
                    )
                )

        return LLMResponse(content=response.text or "", tool_calls=parsed_calls)
