"""TenderVersion ORM model for ClauseDrift version management."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class TenderVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tender_versions"
    __table_args__ = (Index("ix_tender_versions_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    version_identifier: Mapped[str] = mapped_column(String(64), nullable=False)
    version_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    document_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), default="COMPLETED", nullable=False)
    previous_version_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_versions.id", ondelete="SET NULL"),
        nullable=True,
    )
    precedence_status: Mapped[str] = mapped_column(String(32), default="ESTABLISHED", nullable=False)
    supersession_note: Mapped[str | None] = mapped_column(Text, nullable=True)

