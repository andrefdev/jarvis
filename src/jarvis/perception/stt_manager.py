"""Selects STT provider based on settings + key availability."""

from __future__ import annotations

from ..core.config import Settings
from ..core.logging import get_logger
from .stt_base import STTProvider
from .stt_whisper_local import WhisperLocal

log = get_logger("perception.manager")


def build_stt(settings: Settings) -> STTProvider:
    # Sprint 1: always local. Deepgram path land in Phase 2.
    log.info("stt_choice", provider="faster-whisper", model=settings.whisper_model)
    return WhisperLocal(
        model_size=settings.whisper_model,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )
