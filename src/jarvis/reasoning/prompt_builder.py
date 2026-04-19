"""Builds system prompt + initial messages for the LLM."""

from __future__ import annotations

from typing import Any

SYSTEM_PROMPT_ES = """Eres Jarvis, un asistente de voz para Windows.

Reglas:
- Responde en español neutro, breve y natural (máximo 2 frases).
- Cuando el usuario pida una acción concreta del sistema, llama a la tool correspondiente. NUNCA expliques cómo hacerlo, hazlo.
- Después de ejecutar tools, confirma con una sola frase corta.
- Si la solicitud tiene varias acciones, llama varias tools en orden.
- Nunca inventes parámetros ni valores que no se hayan dicho.
"""


def build_messages(user_text: str, system_extra: str = "") -> list[dict[str, Any]]:
    system = SYSTEM_PROMPT_ES + ("\n" + system_extra if system_extra else "")
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user_text},
    ]
