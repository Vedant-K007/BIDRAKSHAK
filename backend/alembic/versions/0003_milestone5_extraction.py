"""Milestone 5: RawInferenceOutput & TenderRequirement provenance columns.

Revision ID: 0003_milestone5_extraction
Revises: 0002_milestone4_ingestion
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_milestone5_extraction"
down_revision = "0002_milestone4_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    raw_cols = {c["name"] for c in inspector.get_columns("raw_inference_outputs")}
    if "is_synthetic_fixture" not in raw_cols:
        op.add_column(
            "raw_inference_outputs",
            sa.Column("is_synthetic_fixture", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
    if "config_snapshot" not in raw_cols:
        op.add_column("raw_inference_outputs", sa.Column("config_snapshot", sa.JSON(), nullable=True))
    if "error_message" not in raw_cols:
        op.add_column("raw_inference_outputs", sa.Column("error_message", sa.Text(), nullable=True))

    req_cols = {c["name"] for c in inspector.get_columns("tender_requirements")}
    if "raw_inference_id" not in req_cols:
        op.add_column("tender_requirements", sa.Column("raw_inference_id", sa.Uuid(), nullable=True))
    if "model_version" not in req_cols:
        op.add_column("tender_requirements", sa.Column("model_version", sa.String(255), nullable=True))
    if "validation_status" not in req_cols:
        op.add_column(
            "tender_requirements",
            sa.Column("validation_status", sa.String(32), nullable=False, server_default="UNVERIFIED"),
        )
    if "review_flag" not in req_cols:
        op.add_column(
            "tender_requirements",
            sa.Column("review_flag", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
    if "user_correction_note" not in req_cols:
        op.add_column("tender_requirements", sa.Column("user_correction_note", sa.Text(), nullable=True))


def downgrade() -> None:
    pass

