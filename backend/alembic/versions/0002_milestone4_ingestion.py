"""Milestone 4: Document ingestion columns and enums.

Revision ID: 0002_milestone4_ingestion
Revises: 0001_initial_schema
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_milestone4_ingestion"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    doc_cols = {c["name"] for c in inspector.get_columns("documents")}
    if "processing_status" not in doc_cols:
        op.add_column(
            "documents",
            sa.Column("processing_status", sa.String(32), nullable=False, server_default="UPLOADED"),
        )
    if "pdf_metadata" not in doc_cols:
        op.add_column("documents", sa.Column("pdf_metadata", sa.JSON(), nullable=True))

    page_cols = {c["name"] for c in inspector.get_columns("document_pages")}
    if "width_pt" not in page_cols:
        op.add_column("document_pages", sa.Column("width_pt", sa.Float(), nullable=True))
    if "height_pt" not in page_cols:
        op.add_column("document_pages", sa.Column("height_pt", sa.Float(), nullable=True))
    if "dpi" not in page_cols:
        op.add_column(
            "document_pages",
            sa.Column("dpi", sa.Integer(), nullable=False, server_default="150"),
        )
    if "text_layer" not in page_cols:
        op.add_column("document_pages", sa.Column("text_layer", sa.Text(), nullable=True))

    job_cols = {c["name"] for c in inspector.get_columns("processing_jobs")}
    if "document_id" not in job_cols:
        op.add_column("processing_jobs", sa.Column("document_id", sa.Uuid(), nullable=True))
        op.create_index("ix_processing_jobs_document_id", "processing_jobs", ["document_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    job_cols = {c["name"] for c in inspector.get_columns("processing_jobs")}
    if "document_id" in job_cols:
        with op.batch_alter_table("processing_jobs") as batch_op:
            batch_op.drop_index("ix_processing_jobs_document_id")
            batch_op.drop_column("document_id")

