"""Audio playback with abort support (barge-in)."""

from __future__ import annotations

import asyncio
import io
import wave

import numpy as np
import sounddevice as sd

from ..core.logging import get_logger

log = get_logger("audio.output")


class OutputStream:
    def __init__(self, sample_rate: int = 24000, device: str | int | None = None) -> None:
        self.sample_rate = sample_rate
        self.device = device or None
        self._abort = asyncio.Event()
        self._playing = False

    def request_abort(self) -> None:
        self._abort.set()

    @property
    def playing(self) -> bool:
        return self._playing

    async def play_pcm(self, pcm: np.ndarray, sample_rate: int | None = None) -> None:
        sr = sample_rate or self.sample_rate
        self._abort.clear()
        self._playing = True
        try:
            chunk_size = int(sr * 0.05)  # 50 ms chunks for fast abort
            with sd.OutputStream(
                samplerate=sr, channels=1, dtype="int16", device=self.device
            ) as stream:
                for start in range(0, len(pcm), chunk_size):
                    if self._abort.is_set():
                        log.info("playback_aborted")
                        break
                    end = min(start + chunk_size, len(pcm))
                    stream.write(pcm[start:end])
                    await asyncio.sleep(0)
        finally:
            self._playing = False

    async def play_wav_bytes(self, data: bytes) -> None:
        with wave.open(io.BytesIO(data), "rb") as w:
            sr = w.getframerate()
            n = w.getnframes()
            raw = w.readframes(n)
            pcm = np.frombuffer(raw, dtype=np.int16)
        await self.play_pcm(pcm, sample_rate=sr)
