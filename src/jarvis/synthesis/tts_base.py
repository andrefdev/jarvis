"""TTS provider surface. Implementations stream audio chunks to a callback."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

import numpy as np

PCMSink = Callable[[np.ndarray, int], Awaitable[None]]


class TTSProvider(ABC):
    name: str = "abstract"

    @abstractmethod
    async def speak(self, text: str, lang: str, sink: PCMSink) -> None:
        """Render `text` to PCM and stream into `sink(pcm, sample_rate)`."""
