"""Anthropic stub — wires up in next sprint when ANTHROPIC_API_KEY is set."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from .llm_base import LLMEvent, LLMProvider


class ClaudeLLM(LLMProvider):
    name = "claude"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6") -> None:
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY missing")
        self.api_key = api_key
        self.model = model

    async def run(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_executor,
    ) -> AsyncIterator[LLMEvent]:
        raise NotImplementedError("Claude provider lands in Phase 2")
        yield  # pragma: no cover
