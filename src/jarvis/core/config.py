"""Centralized settings. Reads .env + process env. No hard fail when keys absent."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    picovoice_access_key: str = ""
    anthropic_api_key: str = ""
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""

    ollama_host: str = "http://127.0.0.1:11434"
    ollama_llm_model: str = "qwen2.5:3b-instruct"
    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "int8"

    tts_voice_es: str = "es-ES-AlvaroNeural"
    tts_voice_en: str = "en-US-GuyNeural"
    tts_default_lang: str = "es"

    sample_rate: int = 16000
    input_device: str = ""
    output_device: str = ""

    listen_timeout_s: float = 8.0
    log_level: str = "INFO"

    @property
    def has_porcupine(self) -> bool:
        return bool(self.picovoice_access_key.strip())

    @property
    def has_anthropic(self) -> bool:
        return bool(self.anthropic_api_key.strip())

    @property
    def has_deepgram(self) -> bool:
        return bool(self.deepgram_api_key.strip())

    @property
    def has_elevenlabs(self) -> bool:
        return bool(self.elevenlabs_api_key.strip())


_singleton: Settings | None = None


def get_settings() -> Settings:
    global _singleton
    if _singleton is None:
        _singleton = Settings()
    return _singleton
