"""Configuration management for BidRakshak AI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr

load_dotenv()


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    hf_token: SecretStr | None = Field(
        default_factory=lambda: (
            SecretStr(os.environ["HF_TOKEN"]) if os.environ.get("HF_TOKEN") else None
        )
    )
    patram_model_id: str = Field(
        default_factory=lambda: os.getenv("PATRAM_MODEL_ID", "bharatgenai/Patram1.5-7B")
    )
    patram_backend: Literal["transformers", "vllm", "fixture_dev"] = Field(
        default_factory=lambda: os.getenv("PATRAM_BACKEND", "transformers")  # type: ignore[arg-type]
    )
    patram_vllm_base_url: str = Field(
        default_factory=lambda: os.getenv("PATRAM_VLLM_BASE_URL", "http://localhost:8000/v1")
    )
    patram_torch_dtype: Literal["bfloat16", "float16", "float32"] = Field(
        default_factory=lambda: os.getenv("PATRAM_TORCH_DTYPE", "bfloat16")  # type: ignore[arg-type]
    )
    patram_device_map: str = Field(
        default_factory=lambda: os.getenv("PATRAM_DEVICE_MAP", "auto")
    )
    patram_max_new_tokens: int = Field(
        default_factory=lambda: int(os.getenv("PATRAM_MAX_NEW_TOKENS", "1024"))
    )
    patram_timeout_seconds: int = Field(
        default_factory=lambda: int(os.getenv("PATRAM_TIMEOUT_SECONDS", "120"))
    )
    data_dir: Path = Field(
        default_factory=lambda: Path(os.getenv("BIDRAKSHAK_DATA_DIR", "./data"))
    )

    def has_hf_token(self) -> bool:
        """Return True if a non-empty HF_TOKEN is configured."""
        return self.hf_token is not None and bool(self.hf_token.get_secret_value().strip())

