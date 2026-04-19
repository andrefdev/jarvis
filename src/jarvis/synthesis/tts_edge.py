"""Edge TTS provider. Buffers MP3, decodes to PCM with miniaudio, hands off chunks."""

from __future__ import annotations

import asyncio

import numpy as np

from ..core.logging import get_logger
from .tts_base import PCMSink, TTSProvider

log = get_logger("synthesis.edge")


class EdgeTTS(TTSProvider):
    name = "edge-tts"

    def __init__(self, voice_es: str, voice_en: str) -> None:
        self.voice_es = voice_es
        self.voice_en = voice_en

    def _voice_for(self, lang: str) -> str:
        return self.voice_en if lang.lower().startswith("en") else self.voice_es

    async def _synthesize_mp3(self, text: str, voice: str) -> bytes:
        import edge_tts

        communicator = edge_tts.Communicate(text=text, voice=voice)
        chunks: list[bytes] = []
        async for ev in communicator.stream():
            if ev.get("type") == "audio":
                data = ev.get("data")
                if data:
                    chunks.append(data)
        return b"".join(chunks)

    def _decode_to_pcm(self, mp3: bytes) -> tuple[np.ndarray, int]:
        import miniaudio

        decoded = miniaudio.decode(
            mp3,
            output_format=miniaudio.SampleFormat.SIGNED16,
            nchannels=1,
            sample_rate=24000,
        )
        pcm = np.frombuffer(decoded.samples, dtype=np.int16).copy()
        return pcm, decoded.sample_rate

    async def speak(self, text: str, lang: str, sink: PCMSink) -> None:
        voice = self._voice_for(lang)
        log.info("edge_synth_start", chars=len(text), voice=voice)
        mp3 = await self._synthesize_mp3(text, voice)
        if not mp3:
            log.warning("edge_no_audio")
            return
        pcm, sr = await asyncio.get_running_loop().run_in_executor(None, self._decode_to_pcm, mp3)
        log.info("edge_synth_done", samples=len(pcm), sr=sr)
        await sink(pcm, sr)
