"""Sprint 1 latency benchmark.

Synthesizes a fake utterance audio in-memory (TTS of a phrase, played back
into the STT pipeline as an array) and measures STT, LLM, TTS rendering.
Avoids needing a real microphone for repeatable numbers.

Run: uv run python scripts/bench.py
"""

from __future__ import annotations

import asyncio
import statistics
import time
from typing import Any

import numpy as np

from jarvis.action.executor import ToolExecutor
from jarvis.action.tool_registry import registry as tool_registry
from jarvis.action.tools import apps, system, web  # noqa: F401  (registers tools)
from jarvis.core.config import get_settings
from jarvis.core.logging import configure_logging
from jarvis.perception.stt_manager import build_stt
from jarvis.reasoning.llm_local import OllamaLLM
from jarvis.reasoning.prompt_builder import build_messages
from jarvis.synthesis.tts_manager import build_tts


PHRASES = [
    "abre Chrome y busca el clima en Lima",
    "sube el volumen al sesenta",
    "abre la calculadora",
    "busca en Google últimas noticias de tecnología",
]


async def render_phrase(tts, text: str) -> tuple[np.ndarray, int]:
    chunks: list[tuple[np.ndarray, int]] = []

    async def sink(pcm: np.ndarray, sr: int) -> None:
        chunks.append((pcm, sr))

    await tts.speak(text, "es", sink)
    pcm, sr = chunks[0]
    return pcm, sr


def resample_to_16k(pcm: np.ndarray, sr_in: int) -> np.ndarray:
    if sr_in == 16000:
        return pcm
    ratio = 16000 / sr_in
    n = int(len(pcm) * ratio)
    idx = np.linspace(0, len(pcm) - 1, n).astype(np.int64)
    return pcm[idx]


async def measure(phrase: str, stt, llm, tts, exec_) -> dict[str, float]:
    pcm, sr = await render_phrase(tts, phrase)
    pcm_16k = resample_to_16k(pcm, sr)

    t0 = time.perf_counter()
    stt_result = await stt.transcribe(pcm_16k, 16000)
    t_stt = time.perf_counter()

    messages = build_messages(stt_result.text or phrase)
    catalog = tool_registry.to_ollama_format()
    first_token_ts = None
    text_acc: list[str] = []
    from jarvis.reasoning.llm_base import TextDelta

    async def noop_exec(name: str, args: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "noop": True}

    async for evt in llm.run(messages, catalog, noop_exec):
        if first_token_ts is None:
            first_token_ts = time.perf_counter()
        if isinstance(evt, TextDelta):
            text_acc.append(evt.text)
    t_llm_done = time.perf_counter()

    answer = "".join(text_acc).strip() or "Listo."
    chunks: list[tuple[np.ndarray, int]] = []

    async def sink(pcm: np.ndarray, sr: int) -> None:
        chunks.append((pcm, sr))

    t_tts_start = time.perf_counter()
    await tts.speak(answer, "es", sink)
    t_tts_done = time.perf_counter()

    return {
        "phrase": phrase,
        "stt_text": stt_result.text,
        "stt_ms": (t_stt - t0) * 1000,
        "llm_first_ms": ((first_token_ts or t_llm_done) - t_stt) * 1000,
        "llm_total_ms": (t_llm_done - t_stt) * 1000,
        "tts_ms": (t_tts_done - t_tts_start) * 1000,
        "stt_to_tts_ms": (t_tts_done - t_stt) * 1000,
    }


def summarize(rows: list[dict[str, Any]]) -> None:
    cols = ["stt_ms", "llm_first_ms", "llm_total_ms", "tts_ms", "stt_to_tts_ms"]
    print()
    print(f"{'metric':<18} {'p50':>8} {'p90':>8} {'max':>8}")
    print("-" * 46)
    for c in cols:
        vals = [r[c] for r in rows]
        p50 = statistics.median(vals)
        p90 = statistics.quantiles(vals, n=10)[-1] if len(vals) > 1 else max(vals)
        print(f"{c:<18} {p50:>8.0f} {p90:>8.0f} {max(vals):>8.0f}")
    print()
    print("Per-phrase:")
    for r in rows:
        print(f"  '{r['phrase'][:40]}' → stt='{r['stt_text'][:40]}' total={r['stt_to_tts_ms']:.0f} ms")


async def main() -> None:
    settings = get_settings()
    configure_logging("WARNING")  # silence per-call logs for clean table

    stt = build_stt(settings)
    llm = OllamaLLM(model=settings.ollama_llm_model, host=settings.ollama_host)
    tts = build_tts(settings)
    exec_ = ToolExecutor(tool_registry)

    rows = []
    for phrase in PHRASES:
        try:
            row = await measure(phrase, stt, llm, tts, exec_)
            rows.append(row)
            print(f"OK '{phrase[:40]}' total={row['stt_to_tts_ms']:.0f} ms")
        except Exception as exc:
            print(f"FAIL '{phrase}' err={exc}")

    if rows:
        summarize(rows)


if __name__ == "__main__":
    asyncio.run(main())
