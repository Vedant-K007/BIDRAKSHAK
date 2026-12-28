"""Pydantic schemas for Milestone 7 Zero Silent Errors Reliability Engine."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SeverityLevel = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]


class ReliabilityFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    requirement_id: uuid.UUID | None = None
    decision_id: uuid.UUID | None = None
    reason_code: str
    severity: str
    explanation: str
    affected_documents: list[str]
    page_references: list[str]
    recommended_action: str
    resolution_status: str
    resolved_by_user_id: uuid.UUID | None = None
    resolved_at: datetime | None = None
    resolution_note: str | None = None
    created_at: datetime


class ResolveFindingRequest(BaseModel):
    resolution_note: str = Field(min_length=2, max_length=2000)


class DecisionOverrideRequest(BaseModel):
    override_decision: Literal["ACCEPT", "SEND_FOR_REVIEW", "ABSTAIN"]
    override_reason: str = Field(min_length=3, max_length=2000)


class DecisionProvenanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    decision_id: uuid.UUID
    requirement_id: uuid.UUID
    requirement_name: str
    tender_clause: str | None = None
    tender_source_page: int | None = None
    supporting_document: str | None = None
    supporting_page: int | None = None
    proposed_decision: str
    validated_decision: str
    was_downgraded: bool
    downgrade_reason: str | None = None
    validation_checks: list[str]
    failed_checks: list[str]
    reason_codes: list[str]
    rule_version: str
    human_override_decision: str | None = None
    human_override_reason: str | None = None
    human_override_at: datetime | None = None
    created_at: datetime


class ReliabilityDashboardResponse(BaseModel):
    analysis_id: uuid.UUID
    total_decisions_validated: int
    accept_count: int
    send_for_review_count: int
    abstain_count: int
    unsupported_accept_blocked: int
    invalid_source_references: int
    contradictions_detected: int
    stale_decisions_identified: int
    unresolved_critical_findings: int
    total_open_findings: int

