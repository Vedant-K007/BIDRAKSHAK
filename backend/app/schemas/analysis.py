"""Pydantic schemas for Analysis CRUD."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.analysis import AnalysisStatus


class AnalysisCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    tender_reference: str | None = Field(default=None, max_length=150)
    procuring_department: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    business_profile_id: uuid.UUID | None = None


class AnalysisUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    tender_reference: str | None = Field(default=None, max_length=150)
    procuring_department: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)
    status: AnalysisStatus | None = None


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    user_id: uuid.UUID
    business_profile_id: uuid.UUID | None = None
    name: str
    tender_reference: str | None = None
    procuring_department: str | None = None
    notes: str | None = None
    status: AnalysisStatus
    model_state: str
    is_synthetic_fixture: bool
    created_at: datetime
    updated_at: datetime


class AnalysisListResponse(BaseModel):
    items: list[AnalysisResponse]
    total: int
    skip: int
    limit: int

