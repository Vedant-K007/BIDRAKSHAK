"""Pydantic schemas for Milestone 9 Knockout-First Screening."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class KnockoutFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_id: uuid.UUID | None = None
    decision_id: uuid.UUID | None = None
    priority_rank: int
    category: str
    severity: str
    tender_clause: str
    source_page: int | None = None
    reason_for_criticality: str
    available_evidence: str | None = None
    evidence_status: str
    compliance_decision: str
    corrective_action: str
    review_status: str
    action_status: str
    created_at: datetime


class UpdateKnockoutActionRequest(BaseModel):
    action_status: Literal["PENDING", "IN_PROGRESS", "RESOLVED"]


class KnockoutReadinessResponse(BaseModel):
    analysis_id: uuid.UUID
    critical_unresolved_conditions: int
    potential_knockout_risks: int
    missing_mandatory_documents: int
    requirements_needing_review: int
    conditions_supported_by_evidence: int
    unprocessed_documents: int
    unresolved_amendment_impacts: int
    disclaimer: str
    findings: list[KnockoutFindingResponse]

