"""Pydantic schemas for the Procurement Intelligence Command Center dashboard."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class DashboardOverviewResponse(BaseModel):
    total_analyses: int
    active_processing: int
    completed_analyses: int
    critical_risks: int
    pending_reviews: int
    documents_processed: int


class DashboardAnalysisItem(BaseModel):
    id: uuid.UUID
    name: str
    tender_reference: str | None = None
    procuring_department: str | None = None
    status: str
    model_state: str
    document_count: int
    requirement_count: int
    critical_risk_count: int
    accept_count: int
    review_count: int
    abstain_count: int
    created_at: datetime
    updated_at: datetime


class DashboardRecentAnalysesResponse(BaseModel):
    items: list[DashboardAnalysisItem]
    total: int


class DashboardActionItem(BaseModel):
    id: str
    analysis_id: uuid.UUID
    analysis_name: str
    severity: str
    title: str
    reason: str
    source_reference: str | None = None
    recommended_action: str
    target_route: str
    module: str


class DashboardActivityItem(BaseModel):
    id: uuid.UUID
    event_type: str
    description: str
    analysis_id: uuid.UUID | None = None
    analysis_name: str | None = None
    target_route: str
    created_at: datetime


class DashboardReadinessResponse(BaseModel):
    analysis_id: uuid.UUID
    analysis_name: str
    total_requirements: int
    accept_count: int
    send_for_review_count: int
    abstain_count: int
    unresolved_mandatory_count: int
    missing_supporting_docs: int
    disclaimer: str

