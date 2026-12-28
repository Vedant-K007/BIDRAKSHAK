"""Milestone 8: ClauseDrift and ProofGraph tables.

Revision ID: 0006_milestone8_clausedrift_proofgraph
Revises: 0005_milestone7_reliability
Create Date: 2026-12-28
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_milestone8_clausedrift_proofgraph"
down_revision = "0005_milestone7_reliability"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "tender_versions" not in tables:
        op.create_table(
            "tender_versions",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("document_id", sa.UUID(), nullable=False),
            sa.Column("version_identifier", sa.String(length=64), nullable=False),
            sa.Column("version_type", sa.String(length=64), nullable=False),
            sa.Column("source_filename", sa.String(length=255), nullable=False),
            sa.Column("document_hash", sa.String(length=64), nullable=False),
            sa.Column("page_count", sa.Integer(), nullable=True),
            sa.Column("processing_status", sa.String(length=32), nullable=False),
            sa.Column("previous_version_id", sa.UUID(), nullable=True),
            sa.Column("precedence_status", sa.String(length=32), nullable=False),
            sa.Column("supersession_note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["previous_version_id"], ["tender_versions.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_tender_versions_analysis_id", "tender_versions", ["analysis_id"])

    if "tender_clauses" not in tables:
        op.create_table(
            "tender_clauses",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("tender_version_id", sa.UUID(), nullable=False),
            sa.Column("document_id", sa.UUID(), nullable=False),
            sa.Column("clause_number", sa.String(length=64), nullable=True),
            sa.Column("clause_heading", sa.String(length=255), nullable=True),
            sa.Column("original_text", sa.Text(), nullable=False),
            sa.Column("normalized_text", sa.Text(), nullable=False),
            sa.Column("source_page", sa.Integer(), nullable=False),
            sa.Column("extraction_status", sa.String(length=32), nullable=False),
            sa.Column("linked_requirement_id", sa.UUID(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["tender_version_id"], ["tender_versions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["linked_requirement_id"], ["tender_requirements.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_tender_clauses_analysis_id", "tender_clauses", ["analysis_id"])
        op.create_index("ix_tender_clauses_version_id", "tender_clauses", ["tender_version_id"])

    if "clause_diffs" not in tables:
        op.create_table(
            "clause_diffs",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("base_version_id", sa.UUID(), nullable=False),
            sa.Column("target_version_id", sa.UUID(), nullable=False),
            sa.Column("previous_clause_id", sa.UUID(), nullable=True),
            sa.Column("new_clause_id", sa.UUID(), nullable=True),
            sa.Column("change_classification", sa.String(length=32), nullable=False),
            sa.Column("previous_text", sa.Text(), nullable=True),
            sa.Column("new_text", sa.Text(), nullable=True),
            sa.Column("previous_source_page", sa.Integer(), nullable=True),
            sa.Column("new_source_page", sa.Integer(), nullable=True),
            sa.Column("change_summary", sa.Text(), nullable=False),
            sa.Column("changed_values", sa.JSON(), nullable=False),
            sa.Column("impacted_category", sa.String(length=64), nullable=True),
            sa.Column("affected_requirement_id", sa.UUID(), nullable=True),
            sa.Column("affected_decision_id", sa.UUID(), nullable=True),
            sa.Column("stale_decision_flagged", sa.Boolean(), nullable=False),
            sa.Column("precedence_status", sa.String(length=32), nullable=False),
            sa.Column("review_status", sa.String(length=32), nullable=False),
            sa.Column("reviewer_note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["base_version_id"], ["tender_versions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["target_version_id"], ["tender_versions.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["previous_clause_id"], ["tender_clauses.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["new_clause_id"], ["tender_clauses.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["affected_requirement_id"], ["tender_requirements.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["affected_decision_id"], ["compliance_decisions.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_clause_diffs_analysis_id", "clause_diffs", ["analysis_id"])

    if "proofgraph_nodes" not in tables:
        op.create_table(
            "proofgraph_nodes",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("node_type", sa.String(length=64), nullable=False),
            sa.Column("record_id", sa.UUID(), nullable=False),
            sa.Column("label", sa.String(length=255), nullable=False),
            sa.Column("source_document_id", sa.UUID(), nullable=True),
            sa.Column("source_document_name", sa.String(length=255), nullable=True),
            sa.Column("page_number", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(length=64), nullable=False),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["source_document_id"], ["documents.id", ], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_proofgraph_nodes_analysis_id", "proofgraph_nodes", ["analysis_id"])

    if "proofgraph_edges" not in tables:
        op.create_table(
            "proofgraph_edges",
            sa.Column("id", sa.UUID(), nullable=False),
            sa.Column("analysis_id", sa.UUID(), nullable=False),
            sa.Column("source_node_id", sa.UUID(), nullable=False),
            sa.Column("target_node_id", sa.UUID(), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("supporting_reference", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["analysis_id"], ["analyses.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["source_node_id"], ["proofgraph_nodes.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["target_node_id"], ["proofgraph_nodes.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_proofgraph_edges_analysis_id", "proofgraph_edges", ["analysis_id"])


def downgrade() -> None:
    op.drop_index("ix_proofgraph_edges_analysis_id", table_name="proofgraph_edges")
    op.drop_table("proofgraph_edges")
    op.drop_index("ix_proofgraph_nodes_analysis_id", table_name="proofgraph_nodes")
    op.drop_table("proofgraph_nodes")
    op.drop_index("ix_clause_diffs_analysis_id", table_name="clause_diffs")
    op.drop_table("clause_diffs")
    op.drop_index("ix_tender_clauses_version_id", table_name="tender_clauses")
    op.drop_index("ix_tender_clauses_analysis_id", table_name="tender_clauses")
    op.drop_table("tender_clauses")
    op.drop_index("ix_tender_versions_analysis_id", table_name="tender_versions")
    op.drop_table("tender_versions")

