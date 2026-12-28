"""Patram 1.5 inference and environment diagnostics."""

from bidrakshak.inference.env_check import EnvironmentReport, check_patram_environment
from bidrakshak.inference.patram_client import (
    ExplicitFixtureDevBackend,
    PatramClient,
    PatramInferenceResult,
    PatramUnavailableError,
    TransformersPatramBackend,
    VLLMPatramBackend,
)

__all__ = [
    "EnvironmentReport",
    "ExplicitFixtureDevBackend",
    "PatramClient",
    "PatramInferenceResult",
    "PatramUnavailableError",
    "TransformersPatramBackend",
    "VLLMPatramBackend",
    "check_patram_environment",
]

