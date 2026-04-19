"""Decorator-driven tool registry. Each @tool exposes a JSON schema for the LLM."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

ToolFn = Callable[..., Awaitable[dict[str, Any]]]


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    fn: ToolFn


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(
        self, name: str, description: str, parameters: dict[str, Any]
    ) -> Callable[[ToolFn], ToolFn]:
        def deco(fn: ToolFn) -> ToolFn:
            if not inspect.iscoroutinefunction(fn):
                raise TypeError(f"tool {name} must be async")
            self._tools[name] = ToolSpec(name, description, parameters, fn)
            return fn

        return deco

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def all(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def to_ollama_format(self) -> list[dict[str, Any]]:
        """Render tool catalog in the Ollama / OpenAI-compatible function format."""
        out: list[dict[str, Any]] = []
        for spec in self._tools.values():
            out.append(
                {
                    "type": "function",
                    "function": {
                        "name": spec.name,
                        "description": spec.description,
                        "parameters": spec.parameters,
                    },
                }
            )
        return out


# Module-level singleton — tools auto-register on import.
registry = ToolRegistry()
