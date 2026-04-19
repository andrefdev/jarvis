"""faster-whisper. Loads once, transcribes utterance buffers."""

from __future__ import annotations

import asyncio
from typing import Any

import numpy as np

from ..core.logging import get_logger
from .stt_base import STTProvider, STTResult

log = get_logger("perception.whisper")


class WhisperLocal(STTProvider):
    name = "faster-whisper"

    def __init__(self, model_size: str = "small", device: str = "auto", compute_type: str = "int8"):
        from faster_whisper import WhisperModel

        resolved_device = device
        if device == "auto":
            try:
                import ctranslate2

                resolved_device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                resolved_device = "cpu"

        # Try the requested compute_type, then degrade gracefully. Many older GPUs
        # (e.g. GTX 1070 Ti, CC 6.1) lack the cuDNN paths CTranslate2 needs for
        # float16, and missing cuDNN libs trip even on int8_float16 — fall to CPU.
        candidates: list[tuple[str, str]] = []
        if resolved_device == "cuda":
            candidates += [
                ("cuda", compute_type),
                ("cuda", "int8_float16"),
                ("cuda", "int8"),
                ("cpu", "int8"),
            ]
        else:
            candidates += [("cpu", compute_type), ("cpu", "int8")]
        # Dedupe preserving order.
        seen: set[tuple[str, str]] = set()
        unique = [c for c in candidates if not (c in seen or seen.add(c))]

        last_err: Exception | None = None
        for dev, ct in unique:
            try:
                log.info("whisper_loading", model=model_size, device=dev, compute_type=ct)
                self._model: Any = WhisperModel(model_size, device=dev, compute_type=ct)
                self._device = dev
                self._compute_type = ct
                log.info("whisper_ready", device=dev, compute_type=ct)
                return
            except (ValueError, RuntimeError, OSError) as exc:
                last_err = exc
                log.warning("whisper_load_failed", device=dev, compute_type=ct, err=str(exc))
        raise RuntimeError(f"Could not initialize faster-whisper: {last_err}")

    async def transcribe(self, pcm: np.ndarray, sample_rate: int) -> STTResult:
        if pcm.dtype != np.int16:
            pcm = pcm.astype(np.int16)
        audio_f32 = pcm.astype(np.float32) / 32768.0
        if sample_rate != 16000:
            raise ValueError("WhisperLocal expects 16 kHz mono")

        loop = asyncio.get_running_loop()

        def _run() -> tuple[str, str, float]:
            segments, info = self._model.transcribe(
                audio_f32,
                language=None,  # auto-detect ES/EN
                vad_filter=False,
                beam_size=1,
                temperature=0.0,
                condition_on_previous_text=False,
                no_speech_threshold=0.6,
            )
            text = " ".join(s.text.strip() for s in segments).strip()
            return text, info.language, info.duration

        text, lang, dur = await loop.run_in_executor(None, _run)
        log.info("whisper_done", chars=len(text), lang=lang, audio_s=round(dur, 2))
        return STTResult(text=text, language=lang, duration_s=dur)
