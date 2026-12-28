"""DocumentPage ORM model."""

from __future__ import annotations

import uuid

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DocumentPage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "document_pages"
    __table_args__ = (
        Index("ix_document_pages_doc_page", "document_id", "page_number", unique=True),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    image_path: Mapped[str] = mapped_column(String(512), nullable=False)
    width_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    width_pt: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_pt: Mapped[float | None] = mapped_column(Float, nullable=True)
    dpi: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    text_layer: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_readable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quality_warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    injection_warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    document = relationship("Document", back_populates="pages")
