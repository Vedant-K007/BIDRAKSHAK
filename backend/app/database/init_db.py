"""Database metadata initialization helper (non-destructive)."""

from __future__ import annotations

import app.models  # noqa: F401  Ensure all ORM models are registered in Base.metadata
from app.database.base import Base
from app.database.session import get_engine


async def init_db() -> None:
    """Create tables if not present (for test/bootstrap; production uses Alembic)."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

