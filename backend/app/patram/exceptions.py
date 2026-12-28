"""Shared exception hierarchy for the Patram 1.5 integration package."""

from __future__ import annotations


class PatramUnavailableError(RuntimeError):
    """Base error raised when Patram 1.5 cannot be loaded or executed."""


class PatramLoadError(PatramUnavailableError):
    """Base error raised when Patram 1.5 fails to load."""


class PatramAccessError(PatramLoadError):
    """Raised when gated model access or HF authentication fails."""


class PatramMemoryError(PatramLoadError):
    """Raised when GPU/CPU memory is insufficient to load Patram 1.5."""


class PatramInferenceError(PatramUnavailableError):
    """Raised when Patram 1.5 inference fails."""

