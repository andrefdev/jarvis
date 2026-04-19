"""Wake word via Porcupine. Falls back to push-to-talk if no AccessKey."""

from __future__ import annotations

import asyncio
from typing import Protocol

import numpy as np

from ..core.config import Settings
from ..core.logging import get_logger

log = get_logger("audio.wake")


class WakeDetector(Protocol):
    frame_samples: int
    sample_rate: int

    def process(self, pcm_frame: np.ndarray) -> bool: ...
    def close(self) -> None: ...


class PorcupineWake:
    """Porcupine built-in keyword 'jarvis'."""

    def __init__(self, access_key: str, sensitivity: float = 0.6) -> None:
        import pvporcupine

        self._handle = pvporcupine.create(
            access_key=access_key,
            keywords=["jarvis"],
            sensitivities=[sensitivity],
        )
        self.frame_samples = self._handle.frame_length
        self.sample_rate = self._handle.sample_rate
        log.info("porcupine_ready", frame=self.frame_samples, sr=self.sample_rate)

    def process(self, pcm_frame: np.ndarray) -> bool:
        if pcm_frame.shape[0] != self.frame_samples:
            return False
        return self._handle.process(pcm_frame) >= 0

    def close(self) -> None:
        self._handle.delete()


class HotkeyWake:
    """Push-to-talk fallback using global Ctrl+Space."""

    frame_samples = 512
    sample_rate = 16000

    def __init__(self, hotkey: str = "ctrl+space") -> None:
        import keyboard

        self._fired = asyncio.Event()
        keyboard.add_hotkey(hotkey, self._on_press)
        log.info("hotkey_ready", combo=hotkey)

    def _on_press(self) -> None:
        try:
            self._fired.set()
        except Exception:
            pass

    def process(self, pcm_frame: np.ndarray) -> bool:
        if self._fired.is_set():
            self._fired.clear()
            return True
        return False

    def close(self) -> None:
        import keyboard

        keyboard.unhook_all_hotkeys()


def build_wake_detector(settings: Settings) -> WakeDetector:
    if settings.has_porcupine:
        try:
            return PorcupineWake(settings.picovoice_access_key)
        except Exception as exc:
            log.error("porcupine_init_failed", err=str(exc))
    log.warning("wake_fallback_to_hotkey", reason="no_access_key_or_init_failure")
    return HotkeyWake()
