"""Top-level loop. Wires audio → STT → router/LLM → tools → TTS → output."""

from __future__ import annotations

import asyncio
import time

import numpy as np

from ..action.executor import ToolExecutor
from ..action.tool_registry import registry as tool_registry
from ..audio.input_stream import InputStream
from ..audio.output_stream import OutputStream
from ..audio.vad import build_vad
from ..audio.wake_word import build_wake_detector
from ..perception.stt_manager import build_stt
from ..reasoning.llm_local import OllamaLLM
from ..reasoning.prompt_builder import build_messages
from ..reasoning.router import route_l1
from ..synthesis.tts_manager import build_tts
from .config import Settings, get_settings
from .event_bus import EventBus
from .logging import get_logger
from .state_machine import State, StateMachine

log = get_logger("orchestrator")

# Speech buffer cap: 16 kHz × 30 s
MAX_UTTERANCE_SAMPLES = 16000 * 30
ENERGY_BARGE_RMS = 1500
ENERGY_BARGE_FRAMES = 4


class Orchestrator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.bus = EventBus()
        self.fsm = StateMachine(self.bus)

        self.input = InputStream(sample_rate=self.settings.sample_rate)
        self.output = OutputStream()
        self.wake = build_wake_detector(self.settings)
        self.vad = build_vad(self.settings.sample_rate)
        self.stt = build_stt(self.settings)
        self.llm = OllamaLLM(model=self.settings.ollama_llm_model, host=self.settings.ollama_host)
        self.tts = build_tts(self.settings)
        self.tools = ToolExecutor(tool_registry)
        self.tool_catalog = tool_registry.to_ollama_format()

        self._timestamps: dict[str, float] = {}
        self._stop = asyncio.Event()

    # ------------------------ helpers ------------------------

    def _stamp(self, label: str) -> None:
        self._timestamps[label] = time.perf_counter()

    def _delta_ms(self, a: str, b: str) -> float:
        if a not in self._timestamps or b not in self._timestamps:
            return -1.0
        return round((self._timestamps[b] - self._timestamps[a]) * 1000, 1)

    def _report_latency(self) -> None:
        deltas = {
            "wake→stt_done_ms": self._delta_ms("wake", "stt_done"),
            "stt_done→llm_first_ms": self._delta_ms("stt_done", "llm_first"),
            "llm_first→tts_first_ms": self._delta_ms("llm_first", "tts_first"),
            "stt_done→tts_first_ms": self._delta_ms("stt_done", "tts_first"),
            "wake→tts_first_ms": self._delta_ms("wake", "tts_first"),
        }
        log.info("latency", **deltas)

    async def _sink(self, pcm: np.ndarray, sr: int) -> None:
        self._stamp("tts_first")
        self._report_latency()
        await self.output.play_pcm(pcm, sample_rate=sr)

    # ------------------------ states ------------------------

    async def _idle_until_wake(self) -> None:
        self.input.drain()
        log.info("state_idle_listening_for_wake")
        while not self._stop.is_set():
            frame = await self.input.read()
            if self.wake.process(frame):
                self._stamp("wake")
                log.info("wake_detected")
                return

    async def _capture_utterance(self) -> np.ndarray:
        log.info("listening_capture")
        await self.fsm.transition(State.LISTENING)
        self.vad.reset()
        buf = bytearray()
        deadline = time.perf_counter() + self.settings.listen_timeout_s
        while time.perf_counter() < deadline and not self._stop.is_set():
            frame = await self.input.read()
            buf.extend(frame.tobytes())
            if len(buf) // 2 > MAX_UTTERANCE_SAMPLES:
                break
            if self.vad.feed(frame):
                log.info("vad_speech_end")
                break
        else:
            log.info("listen_timeout")
        return np.frombuffer(bytes(buf), dtype=np.int16)

    async def _think_and_speak(self, utterance: np.ndarray) -> None:
        await self.fsm.transition(State.THINKING)
        if utterance.size < self.settings.sample_rate // 4:  # < 0.25 s → ignore
            log.info("utterance_too_short")
            return

        stt_result = await self.stt.transcribe(utterance, self.settings.sample_rate)
        self._stamp("stt_done")
        text = stt_result.text.strip()
        log.info("stt_text", text=text, lang=stt_result.language)
        if not text:
            return

        # ---- L1 regex shortcut ----
        match = route_l1(text)
        if match:
            log.info("router_l1_match", tool=match.tool)
            result = await self.tools(match.tool, match.arguments)
            self._stamp("llm_first")
            reply = match.confirmation if result.get("ok") else f"No pude: {result.get('error', 'error desconocido')}"
            await self._speak(reply, stt_result.language)
            return

        # ---- L3 LLM with tool use ----
        messages = build_messages(text)
        first_token_seen = False
        text_acc: list[str] = []
        async for evt in self.llm.run(messages, self.tool_catalog, self.tools):
            from ..reasoning.llm_base import TextDelta, ToolCall

            if isinstance(evt, ToolCall):
                if not first_token_seen:
                    self._stamp("llm_first")
                    first_token_seen = True
                continue
            if isinstance(evt, TextDelta):
                if not first_token_seen:
                    self._stamp("llm_first")
                    first_token_seen = True
                text_acc.append(evt.text)
        reply = "".join(text_acc).strip() or "Listo."
        await self._speak(reply, stt_result.language)

    async def _speak(self, text: str, lang: str) -> None:
        await self.fsm.transition(State.SPEAKING)
        log.info("speaking", text=text)
        speak_task = asyncio.create_task(self.tts.speak(text, lang, self._sink))
        barge_task = asyncio.create_task(self._monitor_barge_in())
        try:
            done, pending = await asyncio.wait(
                {speak_task, barge_task}, return_when=asyncio.FIRST_COMPLETED
            )
            if barge_task in done and not speak_task.done():
                self.output.request_abort()
                log.info("barge_in_triggered")
            for t in pending:
                t.cancel()
            await asyncio.gather(speak_task, return_exceptions=True)
        finally:
            await self.fsm.transition(State.IDLE)

    async def _monitor_barge_in(self) -> None:
        # Voice-energy barge-in. Will trip on the assistant's own playback if mic
        # picks up speakers — disable in headphone-less setups.
        consec = 0
        while True:
            frame = await self.input.read()
            rms = float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))
            if rms > ENERGY_BARGE_RMS:
                consec += 1
                if consec >= ENERGY_BARGE_FRAMES:
                    return
            else:
                consec = 0

    # ------------------------ public ------------------------

    async def run(self) -> None:
        await self.input.start()
        try:
            while not self._stop.is_set():
                try:
                    await self._idle_until_wake()
                    if self._stop.is_set():
                        break
                    utterance = await self._capture_utterance()
                    if utterance.size:
                        await self._think_and_speak(utterance)
                except Exception as exc:
                    log.error("cycle_failed", err=str(exc), exc_info=True)
                    try:
                        await self.fsm.transition(State.IDLE)
                    except Exception:
                        pass
        finally:
            await self.input.stop()
            try:
                self.wake.close()
            except Exception:
                pass

    def stop(self) -> None:
        self._stop.set()


# Legacy export name kept for symmetry with other modules.
__all__ = ["Orchestrator"]
