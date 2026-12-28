"""Corrigendum ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Corrigendum(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "corrigenda"
    __table_args__ = (Index("ix_corrigenda_analysis_id", "analysis_id"),)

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
    corrigendum_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    issued_date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    precedence_instruction: Mapped[str | None] = mapped_column(Text, nullable=True)

