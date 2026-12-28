"""KnockoutFinding ORM model for Knockout-First Screening."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class KnockoutFinding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "knockout_findings"
    __table_args__ = (Index("ix_knockout_findings_analysis_id", "analysis_id"),)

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
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    tender_clause: Mapped[str] = mapped_column(Text, nullable=False)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reason_for_criticality: Mapped[str] = mapped_column(Text, nullable=False)
    available_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_status: Mapped[str] = mapped_column(String(64), nullable=False)
    compliance_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    corrective_action: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="NEEDS_REVIEW", nullable=False)
    action_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)

