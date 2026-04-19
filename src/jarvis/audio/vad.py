"""Voice activity detection. Tries Silero (ONNX) first, falls back to energy."""

from __future__ import annotations

from collections import deque

import numpy as np

from ..core.logging import get_logger

log = get_logger("audio.vad")


class EnergyVAD:
    """Cheap RMS-based VAD. Emits speech_end after `tail_ms` of silence."""

    def __init__(
        self,
        sample_rate: int = 16000,
        threshold_rms: int = 500,
        tail_ms: int = 600,
        min_speech_ms: int = 250,
    ) -> None:
        self.sample_rate = sample_rate
        self.threshold = threshold_rms
        self.tail_frames = max(1, int(tail_ms * sample_rate / 1000 / 512))
        self.min_speech_frames = max(1, int(min_speech_ms * sample_rate / 1000 / 512))
        self._silence = 0
        self._speech_total = 0
        self._spoke = False

    def reset(self) -> None:
        self._silence = 0
        self._speech_total = 0
        self._spoke = False

    def is_speech(self, pcm_frame: np.ndarray) -> bool:
        rms = float(np.sqrt(np.mean(pcm_frame.astype(np.float32) ** 2)))
        return rms > self.threshold

    def feed(self, pcm_frame: np.ndarray) -> bool:
        """Return True when end-of-speech detected."""
        if self.is_speech(pcm_frame):
            self._spoke = True
            self._speech_total += 1
            self._silence = 0
            return False
        if self._spoke:
            self._silence += 1
            if (
                self._silence >= self.tail_frames
                and self._speech_total >= self.min_speech_frames
            ):
                return True
        return False


class SileroVAD:
    """Silero VAD via ONNX runtime. Stateful — keep h, c across calls."""

    def __init__(self, sample_rate: int = 16000, threshold: float = 0.5, tail_ms: int = 500):
        from silero_vad import load_silero_vad  # type: ignore

        self.model = load_silero_vad(onnx=True)
        self.sample_rate = sample_rate
        self.threshold = threshold
        # Silero expects 512-sample chunks at 16 kHz.
        self.tail_chunks = max(1, int(tail_ms * sample_rate / 1000 / 512))
        self._silence = 0
        self._spoke = False
        self._scores: deque[float] = deque(maxlen=10)
        log.info("silero_ready", threshold=threshold)

    def reset(self) -> None:
        try:
            self.model.reset_states()
        except Exception:
            pass
        self._silence = 0
        self._spoke = False
        self._scores.clear()

    def feed(self, pcm_frame: np.ndarray) -> bool:
        import torch  # silero-vad uses torch tensors even in onnx mode

        if pcm_frame.shape[0] != 512:
            return False
        x = torch.from_numpy(pcm_frame.astype(np.float32) / 32768.0)
        score = float(self.model(x, self.sample_rate).item())
        self._scores.append(score)
        if score > self.threshold:
            self._spoke = True
            self._silence = 0
            return False
        if self._spoke:
            self._silence += 1
            if self._silence >= self.tail_chunks:
                return True
        return False


def build_vad(sample_rate: int = 16000):
    try:
        return SileroVAD(sample_rate=sample_rate)
    except Exception as exc:
        log.warning("silero_unavailable_fallback_energy", err=str(exc))
        return EnergyVAD(sample_rate=sample_rate)
