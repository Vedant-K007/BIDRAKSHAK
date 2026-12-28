"""Pydantic schemas for Milestone 10 Actionable Reporting & Export Engine."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class GenerateReportRequest(BaseModel):
    report_format: Literal["PDF", "JSON", "MARKDOWN"] = "PDF"
    report_type: str = "TENDER_READINESS"


class GeneratedReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    created_by_user_id: uuid.UUID | None = None
    report_type: str
    report_format: str
    report_version: int
    generation_status: str
    file_checksum: str | None = None
    snapshot_json: dict
    error_detail: str | None = None
    created_at: datetime


class ReportStatusResponse(BaseModel):
    id: uuid.UUID
    generation_status: str
    report_version: int
    report_format: str
    error_detail: str | None = None

