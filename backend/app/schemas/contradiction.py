"""Pydantic schemas for Milestone 9 Contradiction Radar."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ContradictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    field_category: str
    field_key: str
    severity: str
    doc_a_id: uuid.UUID | None = None
    doc_a_name: str | None = None
    page_a: int
    value_a: str
    doc_b_id: uuid.UUID | None = None
    doc_b_name: str | None = None
    page_b: int
    value_b: str
    explanation: str
    resolution_status: str
    created_at: datetime


class ContradictionReviewRequest(BaseModel):
    review_note: str = Field(min_length=2, max_length=2000)
    resolution_status: Literal["OPEN", "RESOLVED", "NEEDS_REVIEW"] = "RESOLVED"
    reevaluation_requested: bool = False


class ContradictionReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    contradiction_id: uuid.UUID
    reviewer_user_id: uuid.UUID
    review_note: str
    resolution_status: str
    reevaluation_requested: bool
    created_at: datetime

