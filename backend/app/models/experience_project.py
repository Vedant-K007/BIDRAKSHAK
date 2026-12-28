"""ExperienceProject ORM model for Similar-Work Solver."""

from __future__ import annotations

import uuid

from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExperienceProject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "experience_projects"
    __table_args__ = (Index("ix_experience_projects_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    certificate_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("experience_certificates.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    raw_inference_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("raw_inference_outputs.id", ondelete="SET NULL"),
        nullable=True,
    )
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    client_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    client_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    work_order_number: Mapped[str | None] = mapped_column(String(128), nullable=True)
    project_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completion_date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    contract_value_raw: Mapped[str | None] = mapped_column(String(128), nullable=True)
    contract_value_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    completed_value_inr: Mapped[float | None] = mapped_column(Float, nullable=True)
    completion_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", nullable=False)
    work_order_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    completion_cert_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)

