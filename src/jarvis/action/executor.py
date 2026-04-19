"""Dispatches tool_use calls against the registry, captures structured results."""

from __future__ import annotations

from typing import Any

from ..core.logging import get_logger
from .tool_registry import ToolRegistry

log = get_logger("action.executor")


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    async def __call__(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        spec = self.registry.get(name)
        if spec is None:
            log.warning("tool_unknown", name=name)
            return {"ok": False, "error": f"unknown tool: {name}"}
        try:
            log.info("tool_invoked", name=name, args=arguments)
            result = await spec.fn(**arguments)
            log.info("tool_result", name=name, ok=result.get("ok", True))
            return result
        except TypeError as exc:
            return {"ok": False, "error": f"bad arguments: {exc}"}
        except Exception as exc:  # pragma: no cover
            log.error("tool_failed", name=name, err=str(exc))
            return {"ok": False, "error": str(exc)}
