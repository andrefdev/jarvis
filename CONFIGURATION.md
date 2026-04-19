# Configuración de Jarvis

Guía completa de variables, modelos y dependencias del entorno. Para correr el loop end-to-end ver [README.md](README.md). Para arquitectura ver el plan en `.claude/plans/`.

---

## 1. Variables de entorno (`.env`)

Copia `.env.example` a `.env` y rellena lo que necesites. Solo `PICOVOICE_ACCESS_KEY` es obligatorio si quieres wake word real; sin él, push-to-talk con `Ctrl+Espacio`.

| Variable | Default | Obligatorio | Descripción |
|----------|---------|-------------|-------------|
| `PICOVOICE_ACCESS_KEY` | *(vacío)* | Solo para wake word | Gratis en [console.picovoice.ai](https://console.picovoice.ai). Sin esto, fallback push-to-talk. |
| `ANTHROPIC_API_KEY` | *(vacío)* | Fase 2 | Claude para router L3 cloud. Sprint 1 lo ignora. |
| `DEEPGRAM_API_KEY` | *(vacío)* | Fase 2 | STT cloud (Nova-2). Sprint 1 lo ignora. |
| `ELEVENLABS_API_KEY` | *(vacío)* | Fase 2 | TTS premium. Sprint 1 lo ignora. |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Sí | URL del servicio Ollama. |
| `OLLAMA_LLM_MODEL` | `qwen2.5:3b-instruct` | Sí | Modelo local para razonar y llamar tools. |
| `WHISPER_MODEL` | `small` | Sí | `tiny`, `base`, `small`, `medium`, `large-v3`. `small` es el sweet spot. |
| `WHISPER_DEVICE` | `auto` | No | `auto`, `cuda`, `cpu`. `auto` detecta GPU. |
| `WHISPER_COMPUTE_TYPE` | `int8` | No | `int8`, `int8_float16`, `float16`, `float32`. Cae a `int8` si la GPU no soporta. |
| `TTS_VOICE_ES` | `es-ES-AlvaroNeural` | No | Voz Edge TTS para español. Lista completa: `edge-tts --list-voices`. |
| `TTS_VOICE_EN` | `en-US-GuyNeural` | No | Voz Edge TTS para inglés. |
| `TTS_DEFAULT_LANG` | `es` | No | `es` o `en`. Override del auto-detect. |
| `SAMPLE_RATE` | `16000` | No | Hz del micro. Cambiar requiere recargar Whisper. |
| `INPUT_DEVICE` | *(default)* | No | Nombre parcial del dispositivo. Lista con `python -c "import sounddevice; print(sounddevice.query_devices())"`. |
| `OUTPUT_DEVICE` | *(default)* | No | Igual que arriba para parlantes. |
| `LISTEN_TIMEOUT_S` | `8.0` | No | Segundos máx esperando voz tras wake. |
| `LOG_LEVEL` | `INFO` | No | `DEBUG`, `INFO`, `WARNING`, `ERROR`. |

---

## 2. Pre-requisitos del sistema

| Componente | Versión | Cómo verificar |
|------------|---------|----------------|
| Windows | 10/11 64-bit | `winver` |
| Python | 3.11.x (instalado por `uv`) | `uv python list` |
| `uv` | ≥ 0.5 | `winget install astral-sh.uv` |
| Ollama | ≥ 0.4 | `ollama --version` |
| Modelo LLM | `qwen2.5:3b-instruct` (~2 GB) | `ollama list` |
| Git | cualquiera | `git --version` |
| GPU NVIDIA | opcional, CC ≥ 5.0 | `nvidia-smi` |
| cuDNN/cuBLAS | opcional, ver §5 | `where cublas64_12.dll` |

---

## 3. Modelos (descargas automáticas)

| Modelo | Tamaño | Cuándo se baja | Caché |
|--------|--------|----------------|-------|
| Qwen 2.5 3B Instruct (Ollama) | ~2 GB | `pwsh scripts/setup_ollama.ps1` | `%USERPROFILE%\.ollama\models` |
| faster-whisper `small` | ~470 MB | primer arranque de Jarvis | `%USERPROFILE%\.cache\huggingface` |
| Silero VAD ONNX | ~1.8 MB | primera carga del orquestador | dentro del paquete `silero-vad` |
| Edge TTS voces | streaming, no caché | en cada `speak` | n/a |

Para limpiar cachés: borra `%USERPROFILE%\.cache\huggingface` y `%USERPROFILE%\.ollama\models`.

---

## 4. Servidores activos (`.claude/launch.json`)

El archivo define 3 procesos arrancables con `preview_start`:

| Nombre | Tipo | Comando | Puerto |
|--------|------|---------|--------|
| `ollama` | demonio | `ollama serve` | 11434 |
| `jarvis` | loop | `uv run python -m jarvis.main` | n/a (consola) |
| `bench` | one-shot | `uv run python scripts/bench.py` | n/a |

> ⚠️ Los `runtimeExecutable` están con **rutas absolutas a la máquina de andrefdev**. Cuando clones el repo en otra máquina, edita `.claude/launch.json` y reemplaza:
> - `C:\Users\andre\AppData\Local\Programs\Ollama\ollama.exe` → tu ruta a Ollama
> - `C:\Users\andre\AppData\Local\Microsoft\WinGet\Packages\astral-sh.uv...\uv.exe` → tu ruta a `uv` (`where.exe uv`)

Alternativa: borra `.claude/launch.json` y arranca todo a mano:

```powershell
Start-Process ollama -ArgumentList "serve"
uv run python -m jarvis.main
uv run python scripts/bench.py    # opcional
```

---

## 5. GPU NVIDIA — notas concretas

faster-whisper usa CTranslate2, que NO trae cuDNN/cuBLAS. En GPUs viejas (compute capability < 7.0, ej. GTX 1070 Ti) hay que:

1. **`float16` no funciona** — el código degrada automáticamente a `int8_float16` y luego a `int8`. No tocar.
2. **`cublas64_12.dll` debe estar en PATH** para inferencia GPU. Si falta:
   - **Opción A** (recomendada): instalar [cuDNN 9](https://developer.nvidia.com/cudnn) — trae cuBLAS bundled.
   - **Opción B**: forzar CPU con `WHISPER_DEVICE=cpu` en `.env`. Más lento pero portable.
3. **Verificación rápida**: `python -c "from faster_whisper import WhisperModel; WhisperModel('tiny', device='cuda', compute_type='int8')"`. Si imprime sin error, la GPU está OK.

Targets de latencia con GTX 1070 Ti + Whisper `small` int8 + Qwen 3B:

| Etapa | Target | Real (medido en este equipo) |
|-------|--------|------------------------------|
| Wake | < 200 ms | ~50 ms (Porcupine) |
| STT | < 1500 ms | depende de cuBLAS |
| LLM first token | < 800 ms | ~600 ms |
| TTS first chunk | < 400 ms | ~250 ms |
| Total fin habla → primer audio | < 2500 ms | ~2 s estimado |

---

## 6. Comandos útiles

```powershell
# Sincronizar deps tras pull
uv sync

# Tests
uv run pytest -v

# Lint
uv run ruff check src tests

# Lanzar loop con logs DEBUG
$env:LOG_LEVEL="DEBUG"; uv run jarvis

# Listar voces TTS disponibles
uv run edge-tts --list-voices | Select-String "Spanish"

# Ver dispositivos de audio
uv run python -c "import sounddevice; print(sounddevice.query_devices())"

# Purgar modelo Whisper cacheado para volver a bajar
Remove-Item -Recurse "$env:USERPROFILE\.cache\huggingface\hub\models--Systran--faster-whisper-small"
```

---

## 7. Troubleshooting rápido

| Síntoma | Causa probable | Fix |
|---------|----------------|-----|
| `wake_fallback_to_hotkey` al arrancar | sin `PICOVOICE_ACCESS_KEY` | obtén key gratis o usa `Ctrl+Espacio` |
| `Library cublas64_12.dll is not found` | falta cuDNN/cuBLAS en PATH | instala cuDNN 9 o pon `WHISPER_DEVICE=cpu` |
| `Requested float16 ... do not support` | GPU vieja sin FP16 eficiente | el código ya degrada solo; verifica `WHISPER_COMPUTE_TYPE=int8` |
| `Connection refused` al puerto 11434 | Ollama no corre | `ollama serve` o reinicia el servicio |
| `ModuleNotFoundError: jarvis` | venv no activo | `uv sync` y luego `uv run ...` (no `python` directo) |
| `Only one usage of each socket address` (puerto 11434) | Ollama ya está corriendo | normal, reúsa el proceso existente |
| Tests `pytest-asyncio` fallan | versión mala | `uv sync --reinstall` |

---

## 8. Roadmap de configuración por fase

- **Sprint 1 (esta release)**: solo `.env` con `PICOVOICE_ACCESS_KEY` opcional.
- **Fase 2**: añadir `ANTHROPIC_API_KEY` para router L3 con Claude.
- **Fase 3**: configuración de ChromaDB (path de la DB, modelo de embeddings).
- **Fase 5**: UI systray con panel para editar todo lo anterior visualmente.
