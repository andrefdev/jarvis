"""Three-tier router. L1 regex shortcuts, L3 LLM for everything else."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class RouterMatch:
    tool: str
    arguments: dict[str, Any]
    confirmation: str


# L1 regex table. Order matters — more specific first.
_L1_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(silencia|mute|silenciar)\b.*\bvolumen?\b", re.I), "set_volume:mute"),
    (re.compile(r"\bsube(?:le)?\b.*\bvolumen\b", re.I), "set_volume:up"),
    (re.compile(r"\bbaja(?:le)?\b.*\bvolumen\b", re.I), "set_volume:down"),
    (re.compile(r"\b(?:pon\s+el\s+)?volumen\s+(?:al?\s+)?(\d{1,3})\b", re.I), "set_volume:level"),
    (re.compile(r"^\s*(?:abre|ábreme|abreme|ejecuta|launch|open)\s+(.+?)\s*$", re.I), "open_application"),
    (
        re.compile(r"\b(?:busca|search)(?:\s+en\s+(?:google|web|internet))?\s+(.+?)\s*$", re.I),
        "search_web",
    ),
]


def route_l1(text: str) -> RouterMatch | None:
    """Return a deterministic match if text fits a regex shortcut, else None."""
    text = text.strip().rstrip(".!?")
    for pattern, action in _L1_RULES:
        m = pattern.search(text)
        if not m:
            continue
        if action == "set_volume:mute":
            return RouterMatch("set_volume", {"action": "mute"}, "Silenciado.")
        if action == "set_volume:up":
            return RouterMatch("set_volume", {"action": "increase", "delta": 10}, "Volumen arriba.")
        if action == "set_volume:down":
            return RouterMatch("set_volume", {"action": "decrease", "delta": 10}, "Volumen abajo.")
        if action == "set_volume:level":
            level = max(0, min(100, int(m.group(1))))
            return RouterMatch(
                "set_volume", {"action": "set", "level": level}, f"Volumen al {level}."
            )
        if action == "open_application":
            target = m.group(1).strip()
            return RouterMatch("open_application", {"name": target}, f"Abriendo {target}.")
        if action == "search_web":
            q = m.group(1).strip()
            return RouterMatch("search_web", {"query": q}, f"Buscando {q}.")
    return None
