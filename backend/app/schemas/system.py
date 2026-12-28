"""Pydantic schemas for System health, readiness, and Patram model status."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

PatramState = Literal[
    "PATRAM_CONNECTED",
    "PATRAM_LOADING",
    "PATRAM_UNAVAILABLE",
    "SYNTHETIC_FIXTURE_MODE",
    "INFERENCE_FAILED",
]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    environment: str
    version: str = "0.2.0"


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    database_connected: bool
    database_error: str | None = None


class ModelStatusResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    state: PatramState
    model_id: str
    backend: str
    cuda_available: bool
    hf_token_configured: bool
    vllm_reachable: bool
    blockers: list[str]

