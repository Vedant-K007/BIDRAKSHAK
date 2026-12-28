"""Pydantic schemas for Milestone 5 Patram extraction, requirements, raw outputs, and review."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ExtractionStatus = Literal["EXTRACTED", "NOT_FOUND", "AMBIGUOUS", "UNREADABLE", "NEEDS_REVIEW"]


class ExtractionStartRequest(BaseModel):
    use_synthetic_fixture: bool = False


class RequirementReviewRequest(BaseModel):
    review_flag: bool = True
    user_correction_note: str | None = Field(default=None, max_length=2000)


class TenderRequirementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_key: str
    category: str
    requirement_name: str
    extracted_value: str | None = None
    normalized_value: dict[str, Any] | None = None
    source_document_id: uuid.UUID | None = None
    raw_inference_id: uuid.UUID | None = None
    source_page: int | None = None
    source_text: str | None = None
    extraction_status: str
    evidence_type: str
    model_version: str | None = None
    validation_status: str
    review_flag: bool
    user_correction_note: str | None = None
    created_at: datetime
    updated_at: datetime


class RawInferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    document_page_id: uuid.UUID
    job_id: uuid.UUID | None = None
    attempt_index: int
    model_id: str
    revision: str | None = None
    backend: str
    is_synthetic_fixture: bool
    config_snapshot: dict[str, Any] | None = None
    prompt_text: str
    raw_output: str | None = None
    status: str
    error_type: str | None = None
    error_message: str | None = None
    latency_ms: float | None = None
    created_at: datetime


class ExtractionStatsResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    analysis_id: uuid.UUID
    is_synthetic_fixture: bool
    total_pages: int
    pages_succeeded: int
    pages_failed: int
    total_requirements: int
    counts_by_status: dict[str, int]
    counts_by_category: dict[str, int]

