"""Centralized backend settings validated via pydantic-settings."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = os.getenv("VERCEL") == "1"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=(),
    )

    environment: Literal["development", "test", "production"] = (
        "production" if _IS_VERCEL else "development"
    )
    database_url: str = Field(
        default=(
            "sqlite+aiosqlite:////tmp/bidrakshak.db"
            if _IS_VERCEL
            else "postgresql+asyncpg://postgres:postgres@localhost:5432/bidrakshak"
        ),
        alias="DATABASE_URL",
    )
    jwt_secret_key: SecretStr = Field(
        default=SecretStr("dev-insecure-change-me-in-production-32bytes"),
        alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, ge=1, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, ge=1, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    backend_cors_origins: str = Field(
        default=(
            "https://bidrakshak-ai.vercel.app,http://localhost:5173,http://127.0.0.1:5173"
        ),
        alias="BACKEND_CORS_ORIGINS",
    )
    max_upload_size_mb: int = Field(default=25, ge=1, le=200, alias="MAX_UPLOAD_SIZE_MB")
    render_dpi: int = Field(default=150, ge=72, le=600, alias="RENDER_DPI")
    storage_path: Path = Field(
        default=Path("/tmp/bidrakshak_storage") if _IS_VERCEL else Path("../storage"),
        alias="STORAGE_PATH",
    )

    patram_model_id: str = Field(default="bharatgenai/Patram1.5-7B", alias="PATRAM_MODEL_ID")
    patram_backend: Literal["transformers", "vllm"] = Field(default="transformers", alias="PATRAM_BACKEND")
    patram_vllm_base_url: str = Field(default="http://localhost:8000/v1", alias="PATRAM_VLLM_BASE_URL")
    hf_token: SecretStr | None = Field(default=None, alias="HF_TOKEN")

    @field_validator("database_url")
    @classmethod
    def _validate_db_url(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("DATABASE_URL must not be empty.")
        return v.strip()

    @field_validator("jwt_secret_key")
    @classmethod
    def _validate_jwt_secret(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value().strip()) < 16:
            raise ValueError("JWT_SECRET_KEY must be at least 16 characters.")
        return v

    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.backend_cors_origins.split(",") if o.strip()]

    def sync_database_url(self) -> str:
        """Return a synchronous SQLAlchemy URL for Alembic migrations."""
        return (
            self.database_url.replace("+asyncpg", "+psycopg2")
            .replace("+aiosqlite", "")
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached validated Settings instance."""
    return Settings()

