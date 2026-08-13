"""Application settings.

Every secret comes from the environment. Nothing in this file, or anywhere in
the repository, contains a credential. `.env` is gitignored; `.env.example`
carries blank values only.

JWT_SECRET has no default on purpose: the app must refuse to start without one
rather than fall back to a guessable value.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- database ----------------------------------------------------------
    DATABASE_URL: str = "postgresql+asyncpg://anant_ed:anant_ed@localhost:5432/anant_ed"

    # --- auth ----------------------------------------------------------------
    JWT_SECRET: str  # required, no default — see module docstring
    ACCESS_TOKEN_MINUTES: int = 15
    REFRESH_TOKEN_DAYS: int = 7

    # --- model provider ------------------------------------------------------
    MODEL_PROVIDER: str = "mock"  # mock | local | gemini
    GEMINI_API_KEY: str = ""
    MODEL_DEEP: str = ""
    MODEL_FAST: str = ""

    # --- local models ----------------------------------------------------------
    WHISPER_MODEL: str = "small"
    OCR_ENGINE: str = "easyocr"
    TRANSLATION_MODEL: str = "facebook/nllb-200-distilled-600M"
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"

    # --- storage ---------------------------------------------------------------
    STORAGE_PROVIDER: str = "local"  # local | r2 | supabase
    DATA_DIR: str = "./data"
    SIGNED_URL_MINUTES: int = 5

    R2_ENDPOINT_URL: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    R2_BUCKET_NAME: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = ""

    # --- media limits ------------------------------------------------------
    MAX_VIDEO_MB: int = 200
    MAX_VIDEO_SECONDS: int = 900
    MIN_VIDEO_SECONDS: int = 10
    MAX_IMAGE_MB: int = 10
    MAX_TRANSCRIPT_MB: int = 5
    MAX_BOARD_IMAGES: int = 3
    MAX_FRAMES: int = 40
    SCENE_THRESHOLD: float = 0.25
    FFMPEG_BIN: str = "ffmpeg"
    FFPROBE_BIN: str = "ffprobe"

    # --- languages ------------------------------------------------------------
    SUPPORTED_LANGUAGES: str = "en,hi,bn,mr,gu,te,ta,pa,ar,zh,ja,ko,es,fr"
    DEFAULT_LANGUAGE: str = "en"

    # --- rate limits ------------------------------------------------------
    QA_PER_MINUTE: int = 5
    QA_PER_DAY: int = 50
    UPLOADS_PER_HOUR: int = 10
    LOGIN_PER_MINUTE: int = 10

    # --- app ------------------------------------------------------------------
    CORS_ORIGINS: str = "http://localhost:3000"
    LOG_LEVEL: str = "INFO"
    APP_VERSION: str = "0.1.0"

    @field_validator("JWT_SECRET")
    @classmethod
    def _secret_strong_enough(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError(
                "JWT_SECRET must be at least 32 characters. Generate one with: "
                "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
            )
        return v

    @property
    def supported_languages(self) -> list[str]:
        return [x.strip() for x in self.SUPPORTED_LANGUAGES.split(",") if x.strip()]

    @property
    def cors_origins(self) -> list[str]:
        return [x.strip() for x in self.CORS_ORIGINS.split(",") if x.strip()]

    @property
    def data_dir(self) -> Path:
        p = Path(self.DATA_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
