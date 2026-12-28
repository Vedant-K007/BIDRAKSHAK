"""Pydantic schemas for Milestone 8 ClauseDrift."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

VersionType = Literal[
    "ORIGINAL_TENDER",
    "CORRIGENDUM",
    "AMENDMENT",
    "REVISED_SCHEDULE",
    "CLARIFICATION",
]
ChangeClassification = Literal[
    "ADDED",
    "REMOVED",
    "MODIFIED",
    "UNCHANGED",
    "RENUMBERED",
    "AMBIGUOUS",
]


class ClauseInput(BaseModel):
    clause_number: str | None = None
    clause_heading: str | None = None
    original_text: str = Field(min_length=1)
    source_page: int = Field(ge=1)
    extraction_status: Literal["EXTRACTED", "UNCERTAIN", "NOT_FOUND"] = "EXTRACTED"


class CreateTenderVersionRequest(BaseModel):
    document_id: uuid.UUID
    version_identifier: str = Field(min_length=1, max_length=64)
    version_type: VersionType
    previous_version_id: uuid.UUID | None = None
    supersession_note: str | None = None
    clauses: list[ClauseInput] | None = None


class TenderClauseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    tender_version_id: uuid.UUID
    document_id: uuid.UUID
    clause_number: str | None = None
    clause_heading: str | None = None
    original_text: str
    normalized_text: str
    source_page: int
    extraction_status: str
    linked_requirement_id: uuid.UUID | None = None
    created_at: datetime


class TenderVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    document_id: uuid.UUID
    version_identifier: str
    version_type: str
    source_filename: str
    document_hash: str
    page_count: int | None = None
    processing_status: str
    previous_version_id: uuid.UUID | None = None
    precedence_status: str
    supersession_note: str | None = None
    clause_count: int = 0
    created_at: datetime


class CompareVersionsRequest(BaseModel):
    base_version_id: uuid.UUID
    target_version_id: uuid.UUID


class ClauseDiffResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    base_version_id: uuid.UUID
    target_version_id: uuid.UUID
    previous_clause_id: uuid.UUID | None = None
    new_clause_id: uuid.UUID | None = None
    change_classification: str
    previous_text: str | None = None
    new_text: str | None = None
    previous_source_page: int | None = None
    new_source_page: int | None = None
    change_summary: str
    changed_values: dict
    impacted_category: str | None = None
    affected_requirement_id: uuid.UUID | None = None
    affected_decision_id: uuid.UUID | None = None
    stale_decision_flagged: bool
    precedence_status: str
    review_status: str
    reviewer_note: str | None = None
    created_at: datetime


class ResolvePrecedenceRequest(BaseModel):
    precedence_status: Literal["RESOLVED", "CLEAR"] = "RESOLVED"
    reviewer_note: str = Field(min_length=2, max_length=2000)


class AffectedRequirementResponse(BaseModel):
    diff_id: uuid.UUID
    requirement_id: uuid.UUID
    requirement_name: str
    category: str
    change_classification: str
    stale_decision_flagged: bool
    previous_decision: str | None = None
    current_decision: str | None = None
    review_status: str

