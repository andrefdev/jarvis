"""Deepgram stub — kept for next sprint when API key is provided."""

from __future__ import annotations

import numpy as np

from .stt_base import STTProvider, STTResult


class DeepgramSTT(STTProvider):
    name = "deepgram"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise RuntimeError("DEEPGRAM_API_KEY missing")
        self.api_key = api_key
        # Real WebSocket client wired in Phase 2.

    async def transcribe(self, pcm: np.ndarray, sample_rate: int) -> STTResult:
        raise NotImplementedError("Deepgram client lands in Phase 2")
