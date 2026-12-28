"""Pydantic schemas for Milestone 6 Compliance Analysis & Evidence Matching."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ComplianceRunRequest(BaseModel):
    use_synthetic_fixture: bool = False


class ComplianceReviewRequest(BaseModel):
    decision: str | None = Field(default=None, pattern="^(ACCEPT|SEND_FOR_REVIEW|ABSTAIN)$")
    user_review_note: str = Field(min_length=2, max_length=2000)


class EvidenceReviewRequest(BaseModel):
    review_flag: bool = True
    user_correction_note: str | None = Field(default=None, max_length=2000)


class SupportingEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_id: uuid.UUID | None = None
    document_id: uuid.UUID
    raw_inference_id: uuid.UUID | None = None
    page_number: int
    extracted_text: str
    doc_category: str | None = None
    extracted_fields: dict[str, Any] | None = None
    valid_until_raw: str | None = None
    currency_status: str
    extraction_status: str
    validation_status: str
    is_synthetic_fixture: bool
    contradicts: bool
    review_flag: bool
    user_correction_note: str | None = None
    created_at: datetime


class ComplianceMatrixRowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_id: uuid.UUID
    requirement_key: str
    requirement_name: str
    category: str
    tender_condition: str | None = None
    tender_source_document_id: uuid.UUID | None = None
    tender_source_page: int | None = None
    tender_source_text: str | None = None
    supporting_evidence_id: uuid.UUID | None = None
    supporting_document_id: uuid.UUID | None = None
    supporting_document_name: str | None = None
    supporting_page: int | None = None
    extracted_evidence: str | None = None
    verification_result: str
    decision: str
    reason: str
    recommended_action: str | None = None
    validation_checks: list[str]
    unresolved_issues: list[str]
    is_synthetic_fixture: bool
    user_review_note: str | None = None
    is_current: bool
    created_at: datetime


class ComplianceSummaryResponse(BaseModel):
    analysis_id: uuid.UUID
    is_synthetic_fixture: bool
    total_requirements: int
    accepted_count: int
    review_count: int
    abstained_count: int
    missing_evidence_count: int
    potential_disqualifications: int
    unresolved_contradictions: int
    disclaimer: str = (
        "Decision-support assessment only — not a government procurement authority or guarantee of bid acceptance."
    )

