"""Continuous mic capture. Pushes int16 mono frames to an asyncio.Queue."""

from __future__ import annotations

import asyncio

import numpy as np
import sounddevice as sd

from ..core.logging import get_logger

log = get_logger("audio.input")

FRAME_SAMPLES = 512  # Porcupine expects 512 samples per call at 16 kHz


class InputStream:
    def __init__(
        self,
        sample_rate: int = 16000,
        device: str | int | None = None,
        frame_samples: int = FRAME_SAMPLES,
    ) -> None:
        self.sample_rate = sample_rate
        self.device = device or None
        self.frame_samples = frame_samples
        self.queue: asyncio.Queue[np.ndarray] = asyncio.Queue(maxsize=200)
        self._stream: sd.InputStream | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def _callback(self, indata: np.ndarray, frames: int, time_info, status) -> None:
        if status:
            log.warning("input_overflow", status=str(status))
        # indata is float32 [-1,1]; convert to int16 mono
        mono = indata[:, 0] if indata.ndim > 1 else indata
        pcm = (np.clip(mono, -1.0, 1.0) * 32767).astype(np.int16)
        if self._loop is not None:
            try:
                self._loop.call_soon_threadsafe(self.queue.put_nowait, pcm.copy())
            except asyncio.QueueFull:
                pass  # drop oldest under pressure

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self.frame_samples,
            device=self.device,
            callback=self._callback,
        )
        self._stream.start()
        log.info("input_started", sample_rate=self.sample_rate, device=str(self.device))

    async def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            log.info("input_stopped")

    async def read(self) -> np.ndarray:
        return await self.queue.get()

    def drain(self) -> None:
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                break
