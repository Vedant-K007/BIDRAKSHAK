"""PreBidQuery ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class PreBidQuery(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "prebid_queries"
    __table_args__ = (Index("ix_prebid_queries_analysis_id", "analysis_id"),)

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
    corrigendum_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("corrigenda.id", ondelete="SET NULL"),
        nullable=True,
    )
    issue_category: Mapped[str] = mapped_column(String(64), default="AMBIGUOUS_REQUIREMENT", nullable=False)
    exact_clause: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_document: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ambiguity_summary: Mapped[str] = mapped_column(Text, nullable=False)
    why_needed: Mapped[str | None] = mapped_column(Text, nullable=True)
    draft_question: Mapped[str] = mapped_column(Text, nullable=False)
    edited_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    potential_impact: Mapped[str | None] = mapped_column(Text, nullable=True)
    official_query_deadline: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="DRAFT", nullable=False)
    affected_by_amendment: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
