"""Environment diagnostics for running bharatgenai/Patram1.5-7B."""

from __future__ import annotations

import platform
from pathlib import Path
from typing import Any

import requests
from pydantic import BaseModel, ConfigDict, Field

from bidrakshak.config import Settings


class EnvironmentReport(BaseModel):
    """Structured diagnostic report for Patram 1.5 readiness."""

    model_config = ConfigDict(protected_namespaces=())

    python_version: str
    torch_version: str | None = None
    cuda_available: bool = False
    gpu_name: str | None = None
    gpu_vram_gb: float | None = None
    transformers_version: str | None = None
    accelerate_installed: bool = False
    hf_token_configured: bool = False
    model_cached_locally: bool = False
    vllm_endpoint_reachable: bool = False
    can_run_local_transformers: bool = False
    can_run_vllm: bool = False
    blocking_issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


def _is_model_cached(model_id: str) -> bool:
    """Check whether the Hugging Face model repo exists in the local HF cache."""
    hub_dir = Path.home() / ".cache" / "huggingface" / "hub"
    repo_folder = f"models--{model_id.replace('/', '--')}"
    return (hub_dir / repo_folder).exists()


def check_patram_environment(settings: Settings | None = None) -> EnvironmentReport:
    """Inspect local Python, CUDA, Hugging Face auth, cache, and vLLM readiness."""
    cfg = settings or Settings()
    issues: list[str] = []
    recs: list[str] = []

    torch_version: str | None = None
    cuda_available = False
    gpu_name: str | None = None
    gpu_vram_gb: float | None = None
    transformers_version: str | None = None
    accelerate_installed = False

    try:
        import torch

        torch_version = torch.__version__
        cuda_available = bool(torch.cuda.is_available())
        if cuda_available:
            props = torch.cuda.get_device_properties(0)
            gpu_name = props.name
            gpu_vram_gb = round(props.total_memory / (1024**3), 2)
        else:
            issues.append(
                f"CUDA is not available in PyTorch ({torch_version}). "
                "Patram1.5-7B requires GPU acceleration for practical inference."
            )
            recs.append(
                "Install a CUDA-enabled PyTorch build or serve Patram1.5-7B via a remote vLLM GPU endpoint."
            )
    except ImportError:
        issues.append("PyTorch is not installed.")

    try:
        import transformers

        transformers_version = transformers.__version__
    except ImportError:
        issues.append("transformers is not installed.")

    try:
        import accelerate  # noqa: F401

        accelerate_installed = True
    except ImportError:
        issues.append("accelerate is not installed (needed for device_map='auto').")
        recs.append("Install accelerate: pip install accelerate")

    hf_token_configured = cfg.has_hf_token()
    if not hf_token_configured:
        try:
            import huggingface_hub

            hf_token_configured = bool(huggingface_hub.get_token())
        except Exception:
            hf_token_configured = False

    model_cached = _is_model_cached(cfg.patram_model_id)
    if not hf_token_configured and not model_cached:
        issues.append(
            f"No HF_TOKEN configured and {cfg.patram_model_id} is not cached locally. "
            "bharatgenai/Patram1.5-7B is a gated Hugging Face repository."
        )
        recs.append(
            "Accept the model license on Hugging Face and set HF_TOKEN in .env or run `huggingface-cli login`."
        )

    if cuda_available and gpu_vram_gb is not None and gpu_vram_gb < 14.0:
        issues.append(
            f"Detected GPU VRAM is {gpu_vram_gb} GB; bharatgenai/Patram1.5-7B in bfloat16/float16 "
            "typically requires ~14-16 GB VRAM."
        )
        recs.append(
            "Use a >=16 GB VRAM GPU (e.g., via vLLM on a GPU server) or quantized/offloaded execution."
        )

    vllm_reachable = False
    try:
        resp = requests.get(f"{cfg.patram_vllm_base_url.rstrip('/')}/models", timeout=2.0)
        if resp.status_code == 200:
            payload: dict[str, Any] = resp.json()
            ids = [m.get("id") for m in payload.get("data", []) if isinstance(m, dict)]
            vllm_reachable = cfg.patram_model_id in ids or len(ids) > 0
    except Exception:
        vllm_reachable = False

    can_run_local = bool(
        torch_version
        and transformers_version
        and accelerate_installed
        and cuda_available
        and (hf_token_configured or model_cached)
    )

    return EnvironmentReport(
        python_version=platform.python_version(),
        torch_version=torch_version,
        cuda_available=cuda_available,
        gpu_name=gpu_name,
        gpu_vram_gb=gpu_vram_gb,
        transformers_version=transformers_version,
        accelerate_installed=accelerate_installed,
        hf_token_configured=hf_token_configured,
        model_cached_locally=model_cached,
        vllm_endpoint_reachable=vllm_reachable,
        can_run_local_transformers=can_run_local,
        can_run_vllm=vllm_reachable,
        blocking_issues=issues,
        recommendations=recs,
    )

