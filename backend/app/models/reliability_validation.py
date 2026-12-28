"""ReliabilityValidationRecord ORM model preserving proposed vs validated decisions."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ReliabilityValidationRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reliability_validations"
    __table_args__ = (Index("ix_reliability_validations_analysis_id", "analysis_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    decision_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("compliance_decisions.id", ondelete="CASCADE"),
        nullable=False,
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_requirements.id", ondelete="CASCADE"),
        nullable=False,
    )
    proposed_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    validated_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    was_downgraded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    downgrade_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_checks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    failed_checks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    reason_codes: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    rule_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)

    human_override_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    human_override_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    human_override_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    human_override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

