"""Abstract STT — providers (local, deepgram) implement this surface."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class STTResult:
    __slots__ = ("text", "language", "duration_s")

    def __init__(self, text: str, language: str = "es", duration_s: float = 0.0) -> None:
        self.text = text
        self.language = language
        self.duration_s = duration_s


class STTProvider(ABC):
    name: str = "abstract"

    @abstractmethod
    async def transcribe(self, pcm: np.ndarray, sample_rate: int) -> STTResult:
        """Single-shot transcription of a buffer of int16 mono samples."""
