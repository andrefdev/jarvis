# Jarvis — Sprint 1

Asistente de voz local-first para Windows. Loop end-to-end en consola: wake word → STT → LLM con tool use → TTS.

> Sprint 1 corre 100 % offline (faster-whisper + Ollama + Edge TTS). Las interfaces para Deepgram / Claude / ElevenLabs ya están listas como stubs y se enchufarán en la fase 2 cuando tengas las API keys.

## Requisitos

- Windows 10 / 11 (64 bits)
- Python 3.11 (lo instala `uv`)
- GPU NVIDIA opcional para Whisper más rápido (CTranslate2 + CUDA)
- ~3 GB de espacio para Qwen 2.5 3B

## Setup en 4 pasos

```powershell
# 1. uv instala Python 3.11 y dependencias en .venv
uv sync

# 2. Ollama + modelos locales
pwsh scripts/setup_ollama.ps1

# 3. Configurar PicoVoice AccessKey (gratis, console.picovoice.ai)
copy .env.example .env
# editar .env y poner PICOVOICE_ACCESS_KEY=...   (si lo dejas vacío, arranca en push-to-talk)

# 4. Lanzar
uv run jarvis
```

## Uso

Di **"Jarvis"** y luego una orden. Si no tienes AccessKey, pulsa `Ctrl+Espacio`.

Ejemplos que funcionan en Sprint 1:

| Frase | Tool |
|-------|------|
| "Jarvis, abre Chrome" | `open_application` |
| "Jarvis, ejecuta la calculadora" | `open_application` |
| "Jarvis, sube el volumen" | `set_volume` |
| "Jarvis, pon el volumen al 50" | `set_volume` |
| "Jarvis, silencia el volumen" | `set_volume` |
| "Jarvis, busca en Google clima en Lima" | `search_web` |
| "Jarvis, abre Chrome y busca el clima en Lima" | `open_application` + `search_web` (router L3 / Ollama) |

## Tests

```powershell
uv run pytest -v
```

## Benchmark de latencia

```powershell
uv run python scripts/bench.py
```

Reporta p50/p90/max de cada etapa. Targets:

| Etapa | Target |
|-------|--------|
| `t_stt` | < 1500 ms |
| `t_llm_first` | < 800 ms |
| `t_tts` | < 400 ms |
| `t_stt_to_tts` | < 2500 ms |

## Estructura

```
src/jarvis/
├── core/        # event bus, FSM, config, logging, orchestrator
├── audio/       # mic input, wake word, VAD, audio output
├── perception/  # STT (Whisper local + Deepgram stub)
├── reasoning/   # LLM (Ollama + Claude stub), router L1/L3, prompt builder
├── action/      # tool registry, executor, 3 tools (apps, volumen, web)
└── synthesis/   # TTS (Edge TTS + ElevenLabs stub)
```

## Diseño

Lee el plan completo en [`C:\Users\andre\.claude\plans\desarrolla-esto-y-no-squishy-stream.md`](file:///C:/Users/andre/.claude/plans/desarrolla-esto-y-no-squishy-stream.md).

Spec original v1.0 (abril 2026) define la visión total — Sprint 1 entrega solo la sección 18 (loop funcional con 3 tools, sin UI ni RAG).

## Saber más

- Wake word: [Picovoice Porcupine](https://picovoice.ai/platform/porcupine/) — keyword "jarvis" built-in
- LLM local: [Ollama](https://ollama.ai/) + Qwen 2.5 3B Instruct
- STT local: [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- TTS gratis: [edge-tts](https://github.com/rany2/edge-tts) — voces de Microsoft

## Roadmap (fases siguientes)

1. ✅ **Sprint 1** — loop funcional consola
2. ⏳ **Fase 2** — control SO completo, Spotify/VLC, screenshots + visión, integración Claude
3. ⏳ **Fase 3** — RAG personal con ChromaDB
4. ⏳ **Fase 4** — router híbrido refinado, modo offline pulido
5. ⏳ **Fase 5** — UI systray + onboarding wizard
6. ⏳ **Fase 6** — instalador Inno Setup firmado
