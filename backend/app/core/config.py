import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "NIDHARA"
    app_env: str = os.getenv("APP_ENV", "production")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    secret_key: str = os.getenv("SECRET_KEY", "nidhara-dev-secret-change-in-prod")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://nidhara:nidhara_secret_pw@db:5432/nidhara",
    )
    upload_dir: str = os.getenv("UPLOAD_DIR", "/data/uploads")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
    stt_provider: str = os.getenv("STT_PROVIDER", "auto")  # auto, sarvam, faster_whisper, huggingface, none
    stt_model: str = os.getenv("STT_MODEL", "")
    stt_language: str = os.getenv("STT_LANGUAGE", "auto")
    whisper_model: str = os.getenv("WHISPER_MODEL", "small")
    whisper_device: str = os.getenv("WHISPER_DEVICE", "cpu")
    whisper_compute_type: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    sarvam_api_key: str = os.getenv("SARVAM_API_KEY", "")
    hf_token: str = os.getenv("HF_TOKEN", "")
    tts_provider: str = os.getenv("TTS_PROVIDER", "auto")  # auto, sarvam, browser, none
    livekit_enabled: bool = os.getenv("LIVEKIT_ENABLED", "false").lower() == "true"
    livekit_url: str = os.getenv("LIVEKIT_URL", "")
    livekit_api_key: str = os.getenv("LIVEKIT_API_KEY", "")
    livekit_api_secret: str = os.getenv("LIVEKIT_API_SECRET", "")
    max_audio_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    cors_origins: str = os.getenv(
        "CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173"
    )
    session_expire_hours: int = 72
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
