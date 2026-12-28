"""Milestone 7: ReliabilityFinding and ReliabilityValidationRecord tables.

Revision ID: 0005_milestone7_reliability
Revises: 0004_milestone6_compliance
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_milestone7_reliability"
down_revision = "0004_milestone6_compliance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "reliability_findings" not in tables:
        op.create_table(
            "reliability_findings",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("analysis_id", sa.Uuid(), nullable=False),
            sa.Column("requirement_id", sa.Uuid(), nullable=True),
            sa.Column("decision_id", sa.Uuid(), nullable=True),
            sa.Column("reason_code", sa.String(64), nullable=False),
            sa.Column("severity", sa.String(16), nullable=False),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("affected_documents", sa.JSON(), nullable=False),
            sa.Column("page_references", sa.JSON(), nullable=False),
            sa.Column("recommended_action", sa.Text(), nullable=False),
            sa.Column("resolution_status", sa.String(32), nullable=False, server_default="OPEN"),
            sa.Column("resolved_by_user_id", sa.Uuid(), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolution_note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    if "reliability_validations" not in tables:
        op.create_table(
            "reliability_validations",
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column("analysis_id", sa.Uuid(), nullable=False),
            sa.Column("decision_id", sa.Uuid(), nullable=False),
            sa.Column("requirement_id", sa.Uuid(), nullable=False),
            sa.Column("proposed_decision", sa.String(32), nullable=False),
            sa.Column("validated_decision", sa.String(32), nullable=False),
            sa.Column("was_downgraded", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("downgrade_reason", sa.Text(), nullable=True),
            sa.Column("validation_checks", sa.JSON(), nullable=False),
            sa.Column("failed_checks", sa.JSON(), nullable=False),
            sa.Column("reason_codes", sa.JSON(), nullable=False),
            sa.Column("rule_version", sa.String(32), nullable=False, server_default="1.0.0"),
            sa.Column("human_override_decision", sa.String(32), nullable=True),
            sa.Column("human_override_by", sa.Uuid(), nullable=True),
            sa.Column("human_override_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("human_override_reason", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    pass

