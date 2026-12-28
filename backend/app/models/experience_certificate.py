"""ExperienceCertificate ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExperienceCertificate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "experience_certificates"
    __table_args__ = (Index("ix_experience_certificates_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    extracted_value_raw: Mapped[str | None] = mapped_column(String(128), nullable=True)
    extracted_value_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    completion_date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completion_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    project_description: Mapped[str | None] = mapped_column(Text, nullable=True)

