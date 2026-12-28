"""ClauseVersion ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ClauseVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "clause_versions"
    __table_args__ = (Index("ix_clause_versions_req_id", "requirement_id"),)

    requirement_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tender_requirements.id", ondelete="CASCADE"),
        nullable=False,
    )
    corrigendum_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("corrigenda.id", ondelete="SET NULL"),
        nullable=True,
    )
    version_index: Mapped[int] = mapped_column(Integer, nullable=False)
    document_name: Mapped[str] = mapped_column(String(255), nullable=False)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    value: Mapped[str | None] = mapped_column(Text, nullable=True)
    clause_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    effective_status: Mapped[str] = mapped_column(String(32), default="EFFECTIVE", nullable=False)
    is_superseded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

