"""Model configuration for bharatgenai/Patram1.5-7B."""

from __future__ import annotations

import os
from typing import Any, Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

load_dotenv()

OFFICIAL_PATRAM_MODEL_ID = "bharatgenai/Patram1.5-7B"


class PatramConfig(BaseModel):
    """Validated configuration for Patram 1.5 loading and inference."""

    model_config = ConfigDict(protected_namespaces=())

    model_id: str = Field(default=OFFICIAL_PATRAM_MODEL_ID)
    revision: str | None = Field(default=None)
    backend: Literal["transformers", "vllm"] = Field(default="transformers")
    torch_dtype: Literal["bfloat16", "float16", "float32"] = Field(default="bfloat16")
    device_map: str = Field(default="auto")
    trust_remote_code: bool = Field(default=True)
    max_new_tokens: int = Field(default=1024, ge=1, le=8192)
    do_sample: bool = Field(default=False)
    vllm_base_url: str = Field(default="http://localhost:8000/v1")
    timeout_seconds: int = Field(default=120, ge=1, le=600)
    hf_token: SecretStr | None = Field(default=None)

    @field_validator("model_id")
    @classmethod
    def _validate_model_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("model_id must not be empty.")
        if cleaned != OFFICIAL_PATRAM_MODEL_ID:
            raise ValueError(
                f"Patram 1.5 model_id must be '{OFFICIAL_PATRAM_MODEL_ID}', got '{cleaned}'."
            )
        return cleaned

    @field_validator("trust_remote_code")
    @classmethod
    def _validate_trust_remote_code(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "bharatgenai/Patram1.5-7B requires trust_remote_code=True per the official model card."
            )
        return value

    def has_hf_token(self) -> bool:
        """Return True if a non-empty Hugging Face token is configured."""
        return self.hf_token is not None and bool(self.hf_token.get_secret_value().strip())

    def safe_snapshot(self) -> dict[str, Any]:
        """Return a serializable config snapshot with secrets redacted."""
        data = self.model_dump(exclude={"hf_token"})
        data["hf_token_configured"] = self.has_hf_token()
        return data


def load_patram_config(
    *,
    backend: Literal["transformers", "vllm"] | None = None,
    revision: str | None = None,
) -> PatramConfig:
    """Load PatramConfig from environment variables with optional overrides."""
    raw_token = os.environ.get("HF_TOKEN")
    env_backend = os.getenv("PATRAM_BACKEND", "transformers")
    selected_backend = backend or env_backend
    if selected_backend not in ("transformers", "vllm"):
        selected_backend = "transformers"

    return PatramConfig(
        model_id=os.getenv("PATRAM_MODEL_ID", OFFICIAL_PATRAM_MODEL_ID),
        revision=revision or os.getenv("PATRAM_REVISION") or None,
        backend=selected_backend,  # type: ignore[arg-type]
        torch_dtype=os.getenv("PATRAM_TORCH_DTYPE", "bfloat16"),  # type: ignore[arg-type]
        device_map=os.getenv("PATRAM_DEVICE_MAP", "auto"),
        trust_remote_code=True,
        max_new_tokens=int(os.getenv("PATRAM_MAX_NEW_TOKENS", "1024")),
        do_sample=False,
        vllm_base_url=os.getenv("PATRAM_VLLM_BASE_URL", "http://localhost:8000/v1"),
        timeout_seconds=int(os.getenv("PATRAM_TIMEOUT_SECONDS", "120")),
        hf_token=SecretStr(raw_token) if raw_token else None,
    )

