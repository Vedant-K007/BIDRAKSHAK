"""Inspect Python, PyTorch, Transformers, CUDA, GPU memory, and Patram 1.5 viability."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from patram.config import OFFICIAL_PATRAM_MODEL_ID, load_patram_config


def _query_nvidia_smi() -> dict[str, Any]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free",
                "--format=csv,noheader,nounits",
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        if not out:
            return {"gpu_detected": False}
        first = out.splitlines()[0].split(",")
        return {
            "gpu_detected": True,
            "gpu_name": first[0].strip(),
            "total_vram_mb": int(first[1].strip()),
            "free_vram_mb": int(first[2].strip()),
        }
    except Exception:
        return {"gpu_detected": False}


def inspect_environment() -> dict[str, Any]:
    """Collect real environment diagnostics without fabricating capabilities."""
    cfg = load_patram_config()
    nvidia = _query_nvidia_smi()

    torch_ver = None
    cuda_available = False
    torch_cuda_ver = None
    try:
        import torch

        torch_ver = torch.__version__
        cuda_available = bool(torch.cuda.is_available())
        torch_cuda_ver = torch.version.cuda
    except ImportError:
        pass

    transformers_ver = None
    try:
        import transformers

        transformers_ver = transformers.__version__
    except ImportError:
        pass

    accelerate_installed = False
    try:
        import accelerate  # noqa: F401

        accelerate_installed = True
    except ImportError:
        pass

    hf_token_present = cfg.has_hf_token()
    if not hf_token_present:
        try:
            import huggingface_hub

            hf_token_present = bool(huggingface_hub.get_token())
        except Exception:
            hf_token_present = False

    hub_dir = Path.home() / ".cache" / "huggingface" / "hub"
    repo_dir = hub_dir / f"models--{OFFICIAL_PATRAM_MODEL_ID.replace('/', '--')}"
    model_cached = repo_dir.exists()

    blockers: list[str] = []
    if not cuda_available:
        blockers.append(f"PyTorch CUDA unavailable (torch={torch_ver}, cuda={torch_cuda_ver}).")
    if nvidia.get("gpu_detected") and nvidia.get("total_vram_mb", 0) < 20000:
        blockers.append(
            f"Local GPU '{nvidia['gpu_name']}' has {nvidia['total_vram_mb']} MiB VRAM; "
            "Patram1.5-7B full BF16 weights require a 20 GB+ GPU (Transformers or vLLM)."
        )
    if not accelerate_installed:
        blockers.append("accelerate package is not installed.")
    if not hf_token_present and not model_cached:
        blockers.append(
            f"HF_TOKEN not set and {OFFICIAL_PATRAM_MODEL_ID} is not cached locally (gated repo)."
        )

    can_run_local = (
        cuda_available
        and nvidia.get("total_vram_mb", 0) >= 20000
        and accelerate_installed
        and (hf_token_present or model_cached)
    )

    return {
        "python_version": platform.python_version(),
        "torch_version": torch_ver,
        "torch_cuda_version": torch_cuda_ver,
        "cuda_available": cuda_available,
        "transformers_version": transformers_ver,
        "accelerate_installed": accelerate_installed,
        "nvidia_smi": nvidia,
        "model_id": OFFICIAL_PATRAM_MODEL_ID,
        "hf_token_configured": hf_token_present,
        "model_cached_locally": model_cached,
        "can_execute_locally": can_run_local,
        "blockers": blockers,
    }


if __name__ == "__main__":
    print(json.dumps(inspect_environment(), indent=2))

