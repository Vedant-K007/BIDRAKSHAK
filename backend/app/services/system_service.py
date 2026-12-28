"""Honest Patram 1.5 availability and system status service."""

from __future__ import annotations

from pathlib import Path

import requests

from app.core.config import get_settings
from app.schemas.system import ModelStatusResponse, PatramState


def get_actual_patram_status() -> ModelStatusResponse:
    """Inspect real CUDA, HF token, local cache, and vLLM endpoint status."""
    settings = get_settings()
    blockers: list[str] = []

    cuda_available = False
    try:
        import torch

        cuda_available = bool(torch.cuda.is_available())
        if not cuda_available:
            blockers.append(f"CUDA unavailable (torch={torch.__version__}).")
    except ImportError:
        blockers.append("PyTorch not installed.")

    hf_token_configured = bool(
        settings.hf_token and settings.hf_token.get_secret_value().strip()
    )
    if not hf_token_configured:
        try:
            import huggingface_hub

            hf_token_configured = bool(huggingface_hub.get_token())
        except Exception:
            hf_token_configured = False

    hub_dir = Path.home() / ".cache" / "huggingface" / "hub"
    repo_cached = (hub_dir / f"models--{settings.patram_model_id.replace('/', '--')}").exists()
    if not hf_token_configured and not repo_cached:
        blockers.append(f"HF_TOKEN not configured and {settings.patram_model_id} is not cached locally.")

    vllm_reachable = False
    try:
        resp = requests.get(f"{settings.patram_vllm_base_url.rstrip('/')}/models", timeout=1.5)
        if resp.status_code == 200:
            vllm_reachable = True
    except Exception:
        vllm_reachable = False

    if settings.patram_backend == "vllm":
        state: PatramState = "PATRAM_CONNECTED" if vllm_reachable else "PATRAM_UNAVAILABLE"
        if not vllm_reachable:
            blockers.append(f"vLLM endpoint unreachable at {settings.patram_vllm_base_url}.")
    else:
        state = (
            "PATRAM_CONNECTED"
            if (cuda_available and (hf_token_configured or repo_cached))
            else "PATRAM_UNAVAILABLE"
        )

    return ModelStatusResponse(
        state=state,
        model_id=settings.patram_model_id,
        backend=settings.patram_backend,
        cuda_available=cuda_available,
        hf_token_configured=hf_token_configured,
        vllm_reachable=vllm_reachable,
        blockers=blockers,
    )

