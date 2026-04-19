"""CLI entry point: `uv run python -m jarvis.main`."""

from __future__ import annotations

import asyncio
import signal
import sys

from .action.tools import apps, system, web  # noqa: F401  (auto-register)
from .core.config import get_settings
from .core.logging import configure_logging
from .core.orchestrator import Orchestrator


def _banner(settings) -> None:
    has_porcupine = "ON" if settings.has_porcupine else "OFF (push-to-talk Ctrl+Espacio)"
    print("=" * 60, flush=True)
    print(" JARVIS — Sprint 1 (local-first prototype)", flush=True)
    print("=" * 60, flush=True)
    print(f" Wake word     : {has_porcupine}", flush=True)
    print(f" STT           : faster-whisper ({settings.whisper_model}, {settings.whisper_device})", flush=True)
    print(f" LLM           : Ollama ({settings.ollama_llm_model})", flush=True)
    print(f" TTS           : Edge TTS ({settings.tts_voice_es})", flush=True)
    print(" Di 'Jarvis, ...' o pulsa Ctrl+Espacio para hablar.", flush=True)
    print(" Ctrl+C para salir.", flush=True)
    print("=" * 60, flush=True)


async def _main_async() -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    _banner(settings)

    orch = Orchestrator(settings)

    loop = asyncio.get_running_loop()
    if sys.platform != "win32":
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, orch.stop)
    else:
        # Windows: signal handler limited; rely on KeyboardInterrupt.
        pass

    try:
        await orch.run()
    except KeyboardInterrupt:
        orch.stop()
    return 0


def run() -> None:
    try:
        sys.exit(asyncio.run(_main_async()))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    run()
