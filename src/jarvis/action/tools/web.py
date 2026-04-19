"""search_web — opens default browser with a Google query URL."""

from __future__ import annotations

import urllib.parse
import webbrowser
from typing import Any

from ..tool_registry import registry


@registry.register(
    name="search_web",
    description="Hace una búsqueda en Google abriendo el navegador predeterminado.",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Texto a buscar"},
        },
        "required": ["query"],
    },
)
async def search_web(query: str) -> dict[str, Any]:
    if not query.strip():
        return {"ok": False, "error": "query vacía"}
    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
    opened = webbrowser.open(url, new=2)
    return {"ok": opened, "url": url}
