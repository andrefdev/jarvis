"""ElevenLabs stub — Phase 2."""

from __future__ import annotations

from .tts_base import PCMSink, TTSProvider


class ElevenLabsTTS(TTSProvider):
    name = "elevenlabs"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("ELEVENLABS_API_KEY missing")
        self.api_key = api_key

    async def speak(self, text: str, lang: str, sink: PCMSink) -> None:
        raise NotImplementedError("ElevenLabs lands in Phase 2")
