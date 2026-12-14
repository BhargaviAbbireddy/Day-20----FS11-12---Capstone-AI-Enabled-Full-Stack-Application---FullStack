"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for SupportDesk AI."""

    app_env: str
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    database_path: str
    cors_origins: list[str]
    openai_api_key: str
    openai_model: str
    llm_timeout_seconds: float


def get_settings() -> Settings:
    """Build settings from environment variables with safe local defaults."""
    base_dir = Path(__file__).resolve().parent.parent
    default_db = str(base_dir / "data" / "supportdesk.db")
    cors_raw = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
    )
    return Settings(
        app_env=os.getenv("APP_ENV", "development"),
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "dev-only-local-capstone-signing-key-change-in-prod"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")),
        database_path=os.getenv("DATABASE_PATH", default_db),
        cors_origins=[origin.strip() for origin in cors_raw.split(",") if origin.strip()],
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "10")),
    )
