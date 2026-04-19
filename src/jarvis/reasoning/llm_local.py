"""Ollama provider. Two-pass tool-use loop with streaming on the final answer."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from ..core.logging import get_logger
from .llm_base import LLMEvent, LLMProvider, TextDelta, ToolCall

log = get_logger("reasoning.llm_local")

MAX_TOOL_ROUNDS = 4


class OllamaLLM(LLMProvider):
    name = "ollama"

    def __init__(self, model: str, host: str = "http://127.0.0.1:11434") -> None:
        from ollama import AsyncClient

        self.model = model
        self._client = AsyncClient(host=host)

    async def run(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_executor,
    ) -> AsyncIterator[LLMEvent]:
        rounds = 0
        history = list(messages)

        while rounds < MAX_TOOL_ROUNDS:
            rounds += 1
            log.info("ollama_request", round=rounds, msg_count=len(history))

            resp = await self._client.chat(
                model=self.model,
                messages=history,
                tools=tools,
                stream=False,
                options={"temperature": 0.2},
            )

            msg = resp.get("message", {}) if isinstance(resp, dict) else resp.message.__dict__
            tool_calls = msg.get("tool_calls") or []
            content = msg.get("content", "") or ""

            if tool_calls:
                history.append({"role": "assistant", "content": content, "tool_calls": tool_calls})
                for tc in tool_calls:
                    fn = tc.get("function") or tc
                    name = fn.get("name", "")
                    args = fn.get("arguments", {}) or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            args = {}
                    yield ToolCall(name=name, arguments=args)
                    result = await tool_executor(name, args)
                    history.append({"role": "tool", "name": name, "content": json.dumps(result)})
                continue

            # No more tool calls — stream the final answer for low TTS latency.
            stream = await self._client.chat(
                model=self.model,
                messages=history + [{"role": "system", "content": "Responde en una frase corta y natural confirmando lo hecho."}],
                stream=True,
                options={"temperature": 0.4},
            )
            async for chunk in stream:
                msg = chunk.get("message", {}) if isinstance(chunk, dict) else chunk.message.__dict__
                piece = msg.get("content", "") or ""
                if piece:
                    yield TextDelta(text=piece)
            return

        log.warning("ollama_max_rounds", rounds=rounds)
        yield TextDelta(text="No pude completar la solicitud.")
