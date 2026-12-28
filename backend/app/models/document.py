"""Document ORM model storing metadata and external storage references."""

from __future__ import annotations

import enum
import uuid

from sqlalchemy import JSON, BigInteger, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class DocumentRole(str, enum.Enum):
    TENDER = "TENDER"
    CORRIGENDUM = "CORRIGENDUM"
    COMPANY_REGISTRATION = "COMPANY_REGISTRATION"
    GST_CERTIFICATE = "GST_CERTIFICATE"
    FINANCIAL_STATEMENT = "FINANCIAL_STATEMENT"
    EXPERIENCE_CERTIFICATE = "EXPERIENCE_CERTIFICATE"
    EMD_DOCUMENT = "EMD_DOCUMENT"
    SUPPORTING = "SUPPORTING"


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_analysis_id", "analysis_id"),
        Index("ix_documents_analysis_sha256", "analysis_id", "sha256"),
    )

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("analyses.id", ondelete="CASCADE"),
        nullable=False,
    )
    doc_role: Mapped[DocumentRole] = mapped_column(
        Enum(DocumentRole, name="document_role_enum"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), default="UPLOADED", nullable=False)
    pdf_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    analysis = relationship("Analysis", back_populates="documents")
    pages = relationship("DocumentPage", back_populates="document", cascade="all, delete-orphan")
