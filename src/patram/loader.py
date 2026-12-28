"""Model and processor loader for bharatgenai/Patram1.5-7B."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from patram.config import PatramConfig
from patram.exceptions import PatramAccessError, PatramLoadError, PatramMemoryError


@dataclass
class LoadedPatramModel:
    """Container for a loaded Patram 1.5 processor and model."""

    processor: Any
    model: Any
    model_id: str
    revision: str | None


def _classify_load_exception(exc: Exception, model_id: str) -> PatramLoadError:
    msg = str(exc)
    lower = msg.lower()
    if any(
        marker in lower
        for marker in ("401", "403", "gated", "unauthorized", "access to model", "token")
    ):
        return PatramAccessError(
            f"Access denied for gated model '{model_id}': {msg}. "
            "Accept the repository terms on Hugging Face and set HF_TOKEN."
        )
    if any(
        marker in lower
        for marker in ("out of memory", "cuda error: out of memory", "oom", "cannot allocate memory")
    ):
        return PatramMemoryError(
            f"Insufficient memory to load '{model_id}': {msg}. "
            "Full BF16 weights require a 20 GB+ GPU (Transformers or vLLM)."
        )
    return PatramLoadError(f"Failed to load '{model_id}': {msg}")


def load_patram_model(config: PatramConfig) -> LoadedPatramModel:
    """Load Patram 1.5 processor and model using the official Transformers interface."""
    try:
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
    except ImportError as exc:
        raise PatramLoadError(
            f"Missing required libraries for local Patram loading: {exc}"
        ) from exc

    dtype_map = {
        "bfloat16": torch.bfloat16,
        "float16": torch.float16,
        "float32": torch.float32,
    }
    torch_dtype = dtype_map[config.torch_dtype]
    token = config.hf_token.get_secret_value() if config.has_hf_token() else None

    if not token:
        try:
            import huggingface_hub

            token = huggingface_hub.get_token()
        except Exception:
            token = None

    try:
        processor = AutoProcessor.from_pretrained(
            config.model_id,
            revision=config.revision,
            trust_remote_code=config.trust_remote_code,
            token=token,
        )
        model = AutoModelForImageTextToText.from_pretrained(
            config.model_id,
            revision=config.revision,
            trust_remote_code=config.trust_remote_code,
            torch_dtype=torch_dtype,
            device_map=config.device_map,
            token=token,
        ).eval()
    except (MemoryError,) as exc:
        raise PatramMemoryError(f"System out of memory loading '{config.model_id}': {exc}") from exc
    except Exception as exc:
        raise _classify_load_exception(exc, config.model_id) from exc

    resolved_revision = config.revision or getattr(
        getattr(model, "config", None), "_commit_hash", None
    )
    return LoadedPatramModel(
        processor=processor,
        model=model,
        model_id=config.model_id,
        revision=resolved_revision,
    )

