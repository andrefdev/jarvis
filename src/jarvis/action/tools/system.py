"""set_volume — master volume control via pycaw."""

from __future__ import annotations

from typing import Any

from ..tool_registry import registry


def _volume_endpoint():
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    from ctypes import cast

    return cast(interface, type(IAudioEndpointVolume()))


def _set_master_pct(pct: int) -> int:
    pct = max(0, min(100, pct))
    vol = _volume_endpoint()
    vol.SetMasterVolumeLevelScalar(pct / 100.0, None)
    return pct


def _get_master_pct() -> int:
    vol = _volume_endpoint()
    return round(vol.GetMasterVolumeLevelScalar() * 100)


def _set_mute(mute: bool) -> None:
    vol = _volume_endpoint()
    vol.SetMute(1 if mute else 0, None)


@registry.register(
    name="set_volume",
    description="Controla el volumen maestro: subir, bajar, fijar nivel, silenciar, restaurar.",
    parameters={
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["set", "increase", "decrease", "mute", "unmute"],
            },
            "level": {"type": "integer", "description": "0-100 cuando action=set", "minimum": 0, "maximum": 100},
            "delta": {"type": "integer", "description": "Pasos para increase/decrease", "minimum": 1, "maximum": 100},
        },
        "required": ["action"],
    },
)
async def set_volume(action: str, level: int | None = None, delta: int = 10) -> dict[str, Any]:
    try:
        if action == "set":
            if level is None:
                return {"ok": False, "error": "falta 'level' para action=set"}
            new = _set_master_pct(level)
            return {"ok": True, "level": new}
        if action == "increase":
            new = _set_master_pct(_get_master_pct() + delta)
            return {"ok": True, "level": new}
        if action == "decrease":
            new = _set_master_pct(_get_master_pct() - delta)
            return {"ok": True, "level": new}
        if action == "mute":
            _set_mute(True)
            return {"ok": True, "muted": True}
        if action == "unmute":
            _set_mute(False)
            return {"ok": True, "muted": False}
        return {"ok": False, "error": f"action desconocida: {action}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
