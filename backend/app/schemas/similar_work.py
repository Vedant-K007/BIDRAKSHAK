"""Pydantic schemas for Milestone 9 Similar-Work Solver."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ProjectInput(BaseModel):
    document_id: uuid.UUID | None = None
    page_number: int = Field(default=1, ge=1)
    project_name: str = Field(min_length=1, max_length=255)
    client_name: str | None = None
    client_category: str | None = None
    work_order_number: str | None = None
    project_description: str | None = None
    start_date_raw: str | None = None
    completion_date_raw: str | None = None
    contract_value_raw: str | None = None
    contract_value_inr: float | None = None
    completed_value_inr: float | None = None
    completion_status: Literal["COMPLETED", "ONGOING", "UNKNOWN"] = "UNKNOWN"
    work_order_ref: str | None = None
    completion_cert_ref: str | None = None
    source_text: str | None = None


class ExtractProjectsRequest(BaseModel):
    projects: list[ProjectInput] | None = None


class ExperienceProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    certificate_id: uuid.UUID
    document_id: uuid.UUID | None = None
    page_number: int
    project_name: str
    client_name: str | None = None
    client_category: str | None = None
    work_order_number: str | None = None
    project_description: str | None = None
    start_date_raw: str | None = None
    completion_date_raw: str | None = None
    contract_value_raw: str | None = None
    contract_value_inr: float | None = None
    completed_value_inr: float | None = None
    completion_status: str
    work_order_ref: str | None = None
    completion_cert_ref: str | None = None
    source_text: str | None = None
    created_at: datetime


class ExperienceEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    certificate_id: uuid.UUID
    requirement_id: uuid.UUID | None = None
    project_name: str | None = None
    qualification_status: str
    reason: str
    checks_passed: list[str]
    checks_failed: list[str]
    created_at: datetime


class SimilarWorkSummaryResponse(BaseModel):
    analysis_id: uuid.UUID
    overall_outcome: str
    required_project_count: int
    qualified_count: int
    aggregation_allowed: bool
    tender_condition: str | None = None
    evaluations: list[ExperienceEvaluationResponse]

