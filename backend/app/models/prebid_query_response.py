"""PreBidQueryResponseRecord ORM model for authority clarification responses."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class PreBidQueryResponseRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "prebid_query_responses"
    __table_args__ = (Index("ix_prebid_query_responses_query_id", "query_id"),)

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    query_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("prebid_queries.id", ondelete="CASCADE"),
        nullable=False,
    )
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    response_text: Mapped[str] = mapped_column(Text, nullable=False)
    response_source: Mapped[str] = mapped_column(String(255), nullable=False)
    response_date_raw: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolves_ambiguity: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

