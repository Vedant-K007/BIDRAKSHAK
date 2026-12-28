"""Startup and import tests for patram package and Streamlit app.py."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest

from patram import (
    PatramAccessError,
    PatramInferenceError,
    PatramLoadError,
    PatramMemoryError,
    PatramUnavailableError as InitPatramUnavailableError,
)
from patram.exceptions import PatramUnavailableError as BasePatramUnavailableError
from patram.inference import PatramUnavailableError


def test_patram_unavailable_error_import_and_hierarchy() -> None:
    assert PatramUnavailableError is BasePatramUnavailableError
    assert InitPatramUnavailableError is BasePatramUnavailableError
    assert issubclass(PatramLoadError, PatramUnavailableError)
    assert issubclass(PatramAccessError, PatramUnavailableError)
    assert issubclass(PatramMemoryError, PatramUnavailableError)
    assert issubclass(PatramInferenceError, PatramUnavailableError)


def test_streamlit_app_startup_succeeds() -> None:
    at = AppTest.from_file("app.py", default_timeout=15)
    at.run()
    assert not at.exception

