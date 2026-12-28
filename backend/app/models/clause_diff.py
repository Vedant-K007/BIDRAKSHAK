"""ClauseDiff ORM model for ClauseDrift comparison results and impact tracking."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ClauseDiff(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "clause_diffs"
    __table_args__ = (Index("ix_clause_diffs_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_version_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_version_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    previous_clause_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_clauses.id", ondelete="SET NULL"),
        nullable=True,
    )
    new_clause_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_clauses.id", ondelete="SET NULL"),
        nullable=True,
    )
    change_classification: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    new_source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change_summary: Mapped[str] = mapped_column(Text, nullable=False)
    changed_values: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    impacted_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    affected_requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_requirements.id", ondelete="SET NULL"),
        nullable=True,
    )
    affected_decision_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    stale_decision_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    precedence_status: Mapped[str] = mapped_column(String(32), default="CLEAR", nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    reviewer_note: Mapped[str | None] = mapped_column(Text, nullable=True)

