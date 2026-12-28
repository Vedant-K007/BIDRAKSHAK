"""Milestone 6: SupportingEvidence, ComplianceDecision, and EvidenceRequirementMatch updates.

Revision ID: 0004_milestone6_compliance
Revises: 0003_milestone5_extraction
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_milestone6_compliance"
down_revision = "0003_milestone5_extraction"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "evidence_requirement_matches" not in tables:
        op.create_table(
            "evidence_requirement_matches",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("analysis_id", sa.Uuid(), nullable=False),
            sa.Column("requirement_id", sa.Uuid(), nullable=False),
            sa.Column("supporting_evidence_id", sa.Uuid(), nullable=False),
            sa.Column("match_reason", sa.Text(), nullable=False),
            sa.Column("is_relevant", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    sup_cols = {c["name"] for c in inspector.get_columns("supporting_evidence")}
    for col_name, col in (
        ("raw_inference_id", sa.Column("raw_inference_id", sa.Uuid(), nullable=True)),
        ("extracted_fields", sa.Column("extracted_fields", sa.JSON(), nullable=True)),
        ("extraction_status", sa.Column("extraction_status", sa.String(32), nullable=False, server_default="EXTRACTED")),
        ("validation_status", sa.Column("validation_status", sa.String(32), nullable=False, server_default="UNVERIFIED")),
        ("is_synthetic_fixture", sa.Column("is_synthetic_fixture", sa.Boolean(), nullable=False, server_default=sa.false())),
        ("review_flag", sa.Column("review_flag", sa.Boolean(), nullable=False, server_default=sa.false())),
        ("user_correction_note", sa.Column("user_correction_note", sa.Text(), nullable=True)),
    ):
        if col_name not in sup_cols:
            op.add_column("supporting_evidence", col)

    dec_cols = {c["name"] for c in inspector.get_columns("compliance_decisions")}
    for col_name, col in (
        ("supporting_evidence_id", sa.Column("supporting_evidence_id", sa.Uuid(), nullable=True)),
        ("previous_decision_id", sa.Column("previous_decision_id", sa.Uuid(), nullable=True)),
        ("verification_result", sa.Column("verification_result", sa.String(64), nullable=False, server_default="UNVERIFIED")),
        ("recommended_action", sa.Column("recommended_action", sa.Text(), nullable=True)),
        ("is_synthetic_fixture", sa.Column("is_synthetic_fixture", sa.Boolean(), nullable=False, server_default=sa.false())),
        ("user_review_note", sa.Column("user_review_note", sa.Text(), nullable=True)),
    ):
        if col_name not in dec_cols:
            op.add_column("compliance_decisions", col)


def downgrade() -> None:
    pass

