"""Pydantic schemas for Document, DocumentPage, and ProcessingJob."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.document import DocumentRole
from app.models.processing_job import JobStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    doc_role: DocumentRole
    original_filename: str
    storage_path: str
    mime_type: str
    file_size_bytes: int
    sha256: str
    page_count: int | None = None
    processing_status: str
    pdf_metadata: dict[str, Any] | None = None
    latest_job_id: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class DocumentPageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    page_number: int
    width_px: int | None = None
    height_px: int | None = None
    width_pt: float | None = None
    height_pt: float | None = None
    dpi: int
    text_layer: str | None = None
    is_readable: bool
    quality_warnings: list[str]
    injection_warnings: list[str]


class ProcessingJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    document_id: uuid.UUID | None = None
    status: JobStatus
    progress_pct: float
    current_step: str | None = None
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    job: ProcessingJobResponse
