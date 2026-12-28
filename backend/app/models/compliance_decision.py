"""ComplianceDecision ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, Boolean, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ComplianceDecision(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "compliance_decisions"
    __table_args__ = (Index("ix_compliance_decisions_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_requirements.id", ondelete="CASCADE"),
        nullable=False,
    )
    supporting_evidence_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("supporting_evidence.id", ondelete="SET NULL"),
        nullable=True,
    )
    previous_decision_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    verification_result: Mapped[str] = mapped_column(String(64), default="UNVERIFIED", nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_checks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    unresolved_issues: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_synthetic_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    user_review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
