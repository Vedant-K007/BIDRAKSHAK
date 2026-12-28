"""Patram 1.5 integration package."""

from patram.config import PatramConfig, load_patram_config
from patram.exceptions import (
    PatramAccessError,
    PatramInferenceError,
    PatramLoadError,
    PatramMemoryError,
    PatramUnavailableError,
)
from patram.inference import (
    PatramExecutionRecord,
    run_patram_inference,
    save_raw_output_artifact,
)
from patram.loader import (
    LoadedPatramModel,
    load_patram_model,
)

__all__ = [
    "LoadedPatramModel",
    "PatramAccessError",
    "PatramConfig",
    "PatramExecutionRecord",
    "PatramInferenceError",
    "PatramLoadError",
    "PatramMemoryError",
    "PatramUnavailableError",
    "load_patram_config",
    "load_patram_model",
    "run_patram_inference",
    "save_raw_output_artifact",
]

