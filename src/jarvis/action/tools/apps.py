"""open_application — fuzzy match against Start Menu shortcuts + PATH."""

from __future__ import annotations

import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz, process

from ..tool_registry import registry

# Common app aliases — shortcut for the most-used names.
ALIASES: dict[str, str] = {
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "google chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "microsoft edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "spotify": "spotify.exe",
    "vscode": "code.exe",
    "visual studio code": "code.exe",
    "notepad": "notepad.exe",
    "calculadora": "calc.exe",
    "calculator": "calc.exe",
    "explorador": "explorer.exe",
    "explorer": "explorer.exe",
    "terminal": "wt.exe",
    "powershell": "powershell.exe",
}


def _start_menu_dirs() -> list[Path]:
    candidates = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]
    return [p for p in candidates if p.exists()]


@lru_cache(maxsize=1)
def _index_shortcuts() -> dict[str, str]:
    """Map normalized shortcut name -> .lnk path."""
    index: dict[str, str] = {}
    for root in _start_menu_dirs():
        for lnk in root.rglob("*.lnk"):
            key = lnk.stem.lower()
            index.setdefault(key, str(lnk))
    return index


def _resolve(name: str) -> str | None:
    name_l = name.strip().lower()
    if name_l in ALIASES:
        candidate = ALIASES[name_l]
        if Path(candidate).exists():
            return candidate
        on_path = shutil.which(candidate)
        if on_path:
            return on_path

    on_path = shutil.which(name)
    if on_path:
        return on_path

    index = _index_shortcuts()
    if not index:
        return None
    best = process.extractOne(name_l, list(index.keys()), scorer=fuzz.WRatio, score_cutoff=70)
    if best:
        return index[best[0]]
    return None


@registry.register(
    name="open_application",
    description="Abre una aplicación de Windows por nombre (Chrome, Spotify, VS Code, etc.).",
    parameters={
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Nombre de la aplicación a abrir"}
        },
        "required": ["name"],
    },
)
async def open_application(name: str) -> dict[str, Any]:
    target = _resolve(name)
    if target is None:
        return {"ok": False, "error": f"no encontré una app llamada '{name}'"}
    try:
        if target.endswith(".lnk"):
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            subprocess.Popen([target], close_fds=True)
        return {"ok": True, "opened": target}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
