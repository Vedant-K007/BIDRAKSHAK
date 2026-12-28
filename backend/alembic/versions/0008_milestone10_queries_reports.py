"""Milestone 10: Extend PreBidQuery, GeneratedReport, and add PreBidQueryResponseRecord.

Revision ID: 0008_milestone10_queries_reports
Revises: 0007_milestone9_intelligence
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0008_milestone10_queries_reports"
down_revision = "0007_milestone9_intelligence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "prebid_queries" in tables:
        cols = {c["name"] for c in inspector.get_columns("prebid_queries")}
        if "corrigendum_id" not in cols:
            op.add_column("prebid_queries", sa.Column("corrigendum_id", sa.UUID(), nullable=True))
        if "issue_category" not in cols:
            op.add_column(
                "prebid_queries",
                sa.Column("issue_category", sa.String(length=64), server_default="AMBIGUOUS_REQUIREMENT", nullable=False),
            )
        if "why_needed" not in cols:
            op.add_column("prebid_queries", sa.Column("why_needed", sa.Text(), nullable=True))
        if "edited_question" not in cols:
            op.add_column("prebid_queries", sa.Column("edited_question", sa.Text(), nullable=True))
        if "potential_impact" not in cols:
            op.add_column("prebid_queries", sa.Column("potential_impact", sa.Text(), nullable=True))
        if "review_status" not in cols:
            op.add_column(
                "prebid_queries",
                sa.Column("review_status", sa.String(length=32), server_default="DRAFT", nullable=False),
            )
        if "affected_by_amendment" not in cols:
            op.add_column(
                "prebid_queries",
                sa.Column("affected_by_amendment", sa.Boolean(), server_default=sa.false(), nullable=False),
            )

    if "prebid_query_responses" not in tables:
        op.create_table(
            "prebid_query_responses",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("query_id", sa.UUID(), nullable=False),
            sa.Column("recorded_by_user_id", sa.UUID(), nullable=False),
            sa.Column("response_text", sa.Text(), nullable=False),
            sa.Column("response_source", sa.String(length=255), nullable=False),
            sa.Column("response_date_raw", sa.String(length=64), nullable=True),
            sa.Column("resolves_ambiguity", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["query_id"], ["prebid_queries.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["recorded_by_user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_prebid_query_responses_query_id", "prebid_query_responses", ["query_id"])

    if "generated_reports" in tables:
        cols = {c["name"] for c in inspector.get_columns("generated_reports")}
        if "created_by_user_id" not in cols:
            op.add_column("generated_reports", sa.Column("created_by_user_id", sa.UUID(), nullable=True))
        if "report_type" not in cols:
            op.add_column(
                "generated_reports",
                sa.Column("report_type", sa.String(length=64), server_default="TENDER_READINESS", nullable=False),
            )
        if "report_version" not in cols:
            op.add_column(
                "generated_reports",
                sa.Column("report_version", sa.Integer(), server_default="1", nullable=False),
            )
        if "generation_status" not in cols:
            op.add_column(
                "generated_reports",
                sa.Column("generation_status", sa.String(length=32), server_default="COMPLETED", nullable=False),
            )
        if "file_checksum" not in cols:
            op.add_column("generated_reports", sa.Column("file_checksum", sa.String(length=64), nullable=True))
        if "snapshot_json" not in cols:
            op.add_column(
                "generated_reports",
                sa.Column("snapshot_json", sa.JSON(), server_default="{}", nullable=False),
            )
        if "error_detail" not in cols:
            op.add_column("generated_reports", sa.Column("error_detail", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_index("ix_prebid_query_responses_query_id", table_name="prebid_query_responses")
    op.drop_table("prebid_query_responses")

