"""Milestone 5 tests: Patram extraction, raw output preservation, validation, review, and failures."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import patch

import fitz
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


def _make_2page_tender_pdf() -> bytes:
    doc = fitz.open()
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 60), "Tender Title: Supply of 50 Desktop Workstations")
    p1.insert_text((50, 80), "Tender Reference No.: GEM/2026/B/SYNTHETIC/00421")
    p1.insert_text((50, 100), "EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam)")
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((50, 60), "Conditional bids or incomplete experience proofs are liable for rejection.")
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def extraction_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m5_test.db"
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    test_db_url = os.getenv("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("RENDER_DPI", "150")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-32-chars-long")
    get_settings.cache_clear()

    engine = create_async_engine(test_db_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_job_session_factory] = lambda: session_factory

    yield app

    await engine.dispose()
    get_settings.cache_clear()


@pytest.mark.anyio
async def test_synthetic_extraction_provenance_review_and_auth(extraction_app) -> None:
    app = extraction_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={"email": "u1@msme.in", "password": "Password1234", "full_name": "U1"},
        )
        t1 = (await client.post("/api/v1/auth/login", json={"email": "u1@msme.in", "password": "Password1234"})).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}

        await client.post(
            "/api/v1/auth/register",
            json={"email": "u2@msme.in", "password": "Password1234", "full_name": "U2"},
        )
        t2 = (await client.post("/api/v1/auth/login", json={"email": "u2@msme.in", "password": "Password1234"})).json()["access_token"]
        h2 = {"Authorization": f"Bearer {t2}"}

        aid = (await client.post("/api/v1/analyses", headers=h1, json={"name": "M5 Tender"})).json()["id"]

        # Upload 2-page tender
        up = await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("tender.pdf", _make_2page_tender_pdf(), "application/pdf")},
        )
        assert up.status_code == 201

        # Run explicit synthetic fixture extraction
        proc = await client.post(
            f"/api/v1/analyses/{aid}/process",
            headers=h1,
            json={"use_synthetic_fixture": True},
        )
        assert proc.status_code == 202
        job = (await client.get(f"/api/v1/jobs/{proc.json()['id']}", headers=h1)).json()
        assert job["status"] == "COMPLETED"

        # Stats
        stats = (await client.get(f"/api/v1/analyses/{aid}/extraction/stats", headers=h1)).json()
        assert stats["is_synthetic_fixture"] is True
        assert stats["total_pages"] == 2
        assert stats["pages_succeeded"] == 2
        assert stats["pages_failed"] == 0

        # Requirements & provenance
        reqs = (await client.get(f"/api/v1/analyses/{aid}/requirements", headers=h1)).json()
        emd = next(r for r in reqs if r["requirement_key"] == "EMD_SECURITY.emd_amount")
        assert emd["extracted_value"] == "INR 2,50,000"
        assert emd["source_page"] == 1
        assert emd["normalized_value"]["amount_inr"] == 250000.0
        assert emd["extraction_status"] == "EXTRACTED"

        not_found = next(r for r in reqs if r["requirement_key"] == "FINANCIAL_ELIGIBILITY.net_worth_requirements")
        assert not_found["extraction_status"] == "NOT_FOUND"
        assert not_found["extracted_value"] is None

        # Raw outputs preserved
        raws = (await client.get(f"/api/v1/analyses/{aid}/raw-outputs", headers=h1)).json()
        assert len(raws) == 2
        assert all(rw["is_synthetic_fixture"] is True for rw in raws)
        assert all(rw["model_id"] == "SYNTHETIC_FIXTURE_NOT_PATRAM" for rw in raws)

        # User review flag preserves raw output
        rev = await client.post(
            f"/api/v1/requirements/{emd['id']}/review",
            headers=h1,
            json={"review_flag": True, "user_correction_note": "Verify MSE annexure"},
        )
        assert rev.status_code == 200
        assert rev.json()["extraction_status"] == "NEEDS_REVIEW"
        assert rev.json()["review_flag"] is True

        # Cross-user access denied
        assert (await client.get(f"/api/v1/analyses/{aid}/requirements", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/analyses/{aid}/raw-outputs", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/requirements/{emd['id']}", headers=h2)).status_code == 403


@pytest.mark.anyio
async def test_real_patram_failure_recorded_honestly_without_fabrication(extraction_app) -> None:
    app = extraction_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={"email": "patram@msme.in", "password": "Password1234", "full_name": "Patram User"},
        )
        t1 = (await client.post("/api/v1/auth/login", json={"email": "patram@msme.in", "password": "Password1234"})).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}

        aid = (await client.post("/api/v1/analyses", headers=h1, json={"name": "Live Patram Fail Test"})).json()["id"]
        await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("tender.pdf", _make_2page_tender_pdf(), "application/pdf")},
        )

        # Mock Patram loader to fail with gated/access error (no network download in test)
        with patch("app.services.patram_service.get_or_load_patram_model", side_effect=RuntimeError("401 Gated repo")):
            proc = await client.post(
                f"/api/v1/analyses/{aid}/process",
                headers=h1,
                json={"use_synthetic_fixture": False},
            )
            assert proc.status_code == 202

        job = (await client.get(f"/api/v1/jobs/{proc.json()['id']}", headers=h1)).json()
        assert job["status"] == "FAILED"

        stats = (await client.get(f"/api/v1/analyses/{aid}/extraction/stats", headers=h1)).json()
        assert stats["is_synthetic_fixture"] is False
        assert stats["pages_failed"] == 2
        assert stats["pages_succeeded"] == 0

