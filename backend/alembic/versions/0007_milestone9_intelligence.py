"""Milestone 9: ExperienceProject, KnockoutFinding, ContradictionReview tables.

Revision ID: 0007_milestone9_intelligence
Revises: 0006_milestone8_clausedrift_proofgraph
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_milestone9_intelligence"
down_revision = "0006_milestone8_clausedrift_proofgraph"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "experience_projects" not in tables:
        op.create_table(
            "experience_projects",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("certificate_id", sa.UUID(), nullable=False),
            sa.Column("document_id", sa.UUID(), nullable=True),
            sa.Column("raw_inference_id", sa.UUID(), nullable=True),
            sa.Column("page_number", sa.Integer(), nullable=False),
            sa.Column("project_name", sa.String(length=255), nullable=False),
            sa.Column("client_name", sa.String(length=255), nullable=True),
            sa.Column("client_category", sa.String(length=64), nullable=True),
            sa.Column("work_order_number", sa.String(length=128), nullable=True),
            sa.Column("project_description", sa.Text(), nullable=True),
            sa.Column("start_date_raw", sa.String(length=64), nullable=True),
            sa.Column("completion_date_raw", sa.String(length=64), nullable=True),
            sa.Column("contract_value_raw", sa.String(length=128), nullable=True),
            sa.Column("contract_value_inr", sa.Float(), nullable=True),
            sa.Column("completed_value_inr", sa.Float(), nullable=True),
            sa.Column("completion_status", sa.String(length=32), nullable=False),
            sa.Column("work_order_ref", sa.String(length=255), nullable=True),
            sa.Column("completion_cert_ref", sa.String(length=255), nullable=True),
            sa.Column("source_text", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["certificate_id"], ["experience_certificates.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["raw_inference_id"], ["raw_inference_outputs.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_experience_projects_analysis_id", "experience_projects", ["analysis_id"])

    if "knockout_findings" not in tables:
        op.create_table(
            "knockout_findings",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("requirement_id", sa.UUID(), nullable=True),
            sa.Column("decision_id", sa.UUID(), nullable=True),
            sa.Column("priority_rank", sa.Integer(), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=32), nullable=False),
            sa.Column("tender_clause", sa.Text(), nullable=False),
            sa.Column("source_page", sa.Integer(), nullable=True),
            sa.Column("reason_for_criticality", sa.Text(), nullable=False),
            sa.Column("available_evidence", sa.Text(), nullable=True),
            sa.Column("evidence_status", sa.String(length=64), nullable=False),
            sa.Column("compliance_decision", sa.String(length=32), nullable=False),
            sa.Column("corrective_action", sa.Text(), nullable=False),
            sa.Column("review_status", sa.String(length=32), nullable=False),
            sa.Column("action_status", sa.String(length=32), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["requirement_id"], ["tender_requirements.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["decision_id"], ["compliance_decisions.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_knockout_findings_analysis_id", "knockout_findings", ["analysis_id"])

    if "contradiction_reviews" not in tables:
        op.create_table(
            "contradiction_reviews",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("contradiction_id", sa.UUID(), nullable=False),
            sa.Column("reviewer_user_id", sa.UUID(), nullable=False),
            sa.Column("review_note", sa.Text(), nullable=False),
            sa.Column("resolution_status", sa.String(length=32), nullable=False),
            sa.Column("reevaluation_requested", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["contradiction_id"], ["contradictions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["reviewer_user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_contradiction_reviews_contradiction_id", "contradiction_reviews", ["contradiction_id"])


def downgrade() -> None:
    op.drop_index("ix_contradiction_reviews_contradiction_id", table_name="contradiction_reviews")
    op.drop_table("contradiction_reviews")
    op.drop_index("ix_knockout_findings_analysis_id", table_name="knockout_findings")
    op.drop_table("knockout_findings")
    op.drop_index("ix_experience_projects_analysis_id", table_name="experience_projects")
    op.drop_table("experience_projects")

