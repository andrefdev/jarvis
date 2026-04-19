"""TTS provider selection."""

from __future__ import annotations

from ..core.config import Settings
from ..core.logging import get_logger
from .tts_base import TTSProvider
from .tts_edge import EdgeTTS

log = get_logger("synthesis.manager")


def build_tts(settings: Settings) -> TTSProvider:
    log.info("tts_choice", provider="edge-tts")
    return EdgeTTS(voice_es=settings.tts_voice_es, voice_en=settings.tts_voice_en)
