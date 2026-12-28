"""Initial database schema for BidRakshak AI (all 18 core entities + refresh_tokens).

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-28
"""

from __future__ import annotations

import sys
from pathlib import Path

from alembic import context, op

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import app.models  # noqa: F401
from app.database.base import Base

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)

