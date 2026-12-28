"""GeneratedReport ORM model with versioning, checksums, and immutable snapshots."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class GeneratedReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "generated_reports"
    __table_args__ = (Index("ix_generated_reports_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    report_type: Mapped[str] = mapped_column(String(64), default="TENDER_READINESS", nullable=False)
    report_format: Mapped[str] = mapped_column(String(32), nullable=False)
    report_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    generation_status: Mapped[str] = mapped_column(String(32), default="COMPLETED", nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    snapshot_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
