"""Tests for the redesigned Dashboard API endpoints (/api/v1/dashboard/*)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.models  # noqa: F401
from app.api.v1.endpoints.documents import get_job_session_factory
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def dash_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "dash_test.db"
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    test_db_url = os.getenv("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()

    engine = create_async_engine(test_db_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_job_session_factory] = lambda: session_factory

    yield app

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.anyio
async def test_dashboard_endpoints_return_real_user_scoped_data(dash_app) -> None:
    transport = ASGITransport(app=dash_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={"email": "dash1@example.com", "password": "Password123!", "full_name": "Dash Owner"},
        )
        t1 = (
            await client.post(
                "/api/v1/auth/login", json={"email": "dash1@example.com", "password": "Password123!"}
            )
        ).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}

        await client.post(
            "/api/v1/auth/register",
            json={"email": "dash2@example.com", "password": "Password123!", "full_name": "Other"},
        )
        t2 = (
            await client.post(
                "/api/v1/auth/login", json={"email": "dash2@example.com", "password": "Password123!"}
            )
        ).json()["access_token"]
        h2 = {"Authorization": f"Bearer {t2}"}

        an = (
            await client.post(
                "/api/v1/analyses",
                json={"name": "Smart Street Lighting", "tender_reference": "BR-2026-01"},
                headers=h1,
            )
        ).json()
        aid = an["id"]

        ov = await client.get("/api/v1/dashboard/overview", headers=h1)
        assert ov.status_code == 200
        assert ov.json()["total_analyses"] == 1

        rec = await client.get("/api/v1/dashboard/recent-analyses", headers=h1)
        assert rec.status_code == 200
        assert rec.json()["total"] == 1
        assert rec.json()["items"][0]["name"] == "Smart Street Lighting"

        act = await client.get("/api/v1/dashboard/activity", headers=h1)
        assert act.status_code == 200
        assert len(act.json()) >= 1

        rdy = await client.get(f"/api/v1/dashboard/readiness/{aid}", headers=h1)
        assert rdy.status_code == 200
        assert "do not guarantee tender acceptance" in rdy.json()["disclaimer"]

        # Cross-user isolation
        assert (await client.get(f"/api/v1/dashboard/readiness/{aid}", headers=h2)).status_code == 403
        assert (await client.get("/api/v1/dashboard/overview", headers=h2)).json()["total_analyses"] == 0

