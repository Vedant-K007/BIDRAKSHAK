"""SupportingEvidence ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SupportingEvidence(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "supporting_evidence"
    __table_args__ = (Index("ix_supporting_evidence_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_requirements.id", ondelete="SET NULL"),
        nullable=True,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    raw_inference_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("raw_inference_outputs.id", ondelete="SET NULL"),
        nullable=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    doc_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extracted_fields: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    valid_until_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    currency_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), default="EXTRACTED", nullable=False)
    validation_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", nullable=False)
    is_synthetic_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    contradicts: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    review_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_correction_note: Mapped[str | None] = mapped_column(Text, nullable=True)
