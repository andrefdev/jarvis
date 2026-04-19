"""Provider-neutral LLM surface used by the orchestrator."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]
    call_id: str = ""


@dataclass
class TextDelta:
    text: str


LLMEvent = TextDelta | ToolCall


class LLMProvider(ABC):
    name: str = "abstract"

    @abstractmethod
    async def run(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        tool_executor,
    ) -> AsyncIterator[LLMEvent]:
        """Drive the conversation loop, invoke tools via callback, stream text."""
