"""Pydantic schemas for Milestone 10 Pre-Bid Query Generator."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

QueryReviewStatus = Literal[
    "DRAFT",
    "NEEDS_REVIEW",
    "APPROVED",
    "REJECTED",
    "SUBMITTED",
    "RESPONSE_RECEIVED",
    "RESOLVED",
    "UNRESOLVED",
]


class PreBidQueryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_id: uuid.UUID | None = None
    corrigendum_id: uuid.UUID | None = None
    issue_category: str
    exact_clause: str | None = None
    source_document: str | None = None
    source_page: int | None = None
    ambiguity_summary: str
    why_needed: str | None = None
    draft_question: str
    edited_question: str | None = None
    potential_impact: str | None = None
    official_query_deadline: str | None = None
    review_status: str
    affected_by_amendment: bool
    created_at: datetime
    updated_at: datetime


class UpdatePreBidQueryRequest(BaseModel):
    edited_question: str = Field(min_length=5, max_length=4000)
    ambiguity_summary: str | None = Field(default=None, min_length=3, max_length=2000)


class RecordClarificationResponseRequest(BaseModel):
    response_text: str = Field(min_length=2, max_length=4000)
    response_source: str = Field(min_length=2, max_length=255)
    response_date_raw: str | None = Field(default=None, max_length=64)
    resolves_ambiguity: bool = False


class ClarificationResponseItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    query_id: uuid.UUID
    recorded_by_user_id: uuid.UUID
    response_text: str
    response_source: str
    response_date_raw: str | None = None
    resolves_ambiguity: bool
    created_at: datetime

