"""Milestone 4 tests: PDF ingestion, PyMuPDF rendering, jobs, retries, and access control."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import fitz
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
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
from app.models.processing_job import JobStatus, ProcessingJob


def _make_pdf(pages: int = 2) -> bytes:
    doc = fitz.open()
    for i in range(1, pages + 1):
        p = doc.new_page(width=595, height=842)
        p.insert_text((50, 60), f"Tender Page {i}: EMD INR 2,50,000")
    data = doc.tobytes()
    doc.close()
    return data


def _make_encrypted_pdf() -> bytes:
    doc = fitz.open()
    doc.new_page().insert_text((50, 50), "Encrypted content")
    data = doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw="owner123", user_pw="user123")
    doc.close()
    return data


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def ingestion_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m4_test.db"
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    test_db_url = os.getenv("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "5")
    monkeypatch.setenv("RENDER_DPI", "120")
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

    yield app, session_factory, storage_dir

    await engine.dispose()
    get_settings.cache_clear()


@pytest.mark.anyio
async def test_document_upload_rendering_pages_and_security(ingestion_app) -> None:
    app, session_factory, storage_dir = ingestion_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={"email": "owner@msme.in", "password": "Password1234", "full_name": "Owner"},
        )
        t1 = (
            await client.post("/api/v1/auth/login", json={"email": "owner@msme.in", "password": "Password1234"})
        ).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}

        await client.post(
            "/api/v1/auth/register",
            json={"email": "other@msme.in", "password": "Password1234", "full_name": "Other"},
        )
        t2 = (
            await client.post("/api/v1/auth/login", json={"email": "other@msme.in", "password": "Password1234"})
        ).json()["access_token"]
        h2 = {"Authorization": f"Bearer {t2}"}

        analysis_id = (
            await client.post("/api/v1/analyses", headers=h1, json={"name": "M4 Tender"})
        ).json()["id"]

        # Encrypted PDF rejected
        enc_res = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("secret.pdf", _make_encrypted_pdf(), "application/pdf")},
        )
        assert enc_res.status_code == 400
        assert enc_res.json()["error_code"] == "ENCRYPTED_PDF"

        # Valid 2-page PDF upload -> triggers background rendering
        pdf_bytes = _make_pdf(pages=2)
        up = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "EXPERIENCE_CERTIFICATE"},
            files={"file": ("exp_cert.pdf", pdf_bytes, "application/pdf")},
        )
        assert up.status_code == 201
        doc_id = up.json()["id"]
        job_id = up.json()["latest_job_id"]
        assert up.json()["page_count"] == 2

        # Job completed & pages rendered
        job_res = await client.get(f"/api/v1/jobs/{job_id}", headers=h1)
        assert job_res.status_code == 200
        assert job_res.json()["status"] == "COMPLETED"

        # Page metadata
        pages_res = await client.get(f"/api/v1/documents/{doc_id}/pages", headers=h1)
        assert pages_res.status_code == 200
        pages = pages_res.json()
        assert len(pages) == 2
        assert pages[0]["dpi"] == 120
        assert "Tender Page 1" in (pages[0]["text_layer"] or "")

        # Stream rendered PNG
        img_res = await client.get(f"/api/v1/documents/{doc_id}/pages/1", headers=h1)
        assert img_res.status_code == 200
        assert img_res.headers["content-type"] == "image/png"
        assert img_res.content.startswith(b"\x89PNG")

        # Download original PDF
        dl_res = await client.get(f"/api/v1/documents/{doc_id}/download", headers=h1)
        assert dl_res.status_code == 200
        assert dl_res.content.startswith(b"%PDF-")

        # Cross-user access denied
        assert (await client.get(f"/api/v1/documents/{doc_id}/pages", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/documents/{doc_id}/pages/1", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/documents/{doc_id}/download", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/jobs/{job_id}", headers=h2)).status_code == 403

        # Cannot retry COMPLETED job -> 409
        assert (await client.post(f"/api/v1/jobs/{job_id}/retry", headers=h1)).status_code == 409

        # Simulate FAILED job and verify retry recovers to COMPLETED
        async with session_factory() as s:
            j = (await s.execute(select(ProcessingJob).where(ProcessingJob.id == uuid.UUID(job_res.json()["id"])))).scalar_one()
            j.status = JobStatus.FAILED
            j.error_message = "Simulated transient failure"
            await s.commit()

        retry_res = await client.post(f"/api/v1/jobs/{job_id}/retry", headers=h1)
        assert retry_res.status_code == 200
        after_retry = await client.get(f"/api/v1/jobs/{job_id}", headers=h1)
        assert after_retry.json()["status"] == "COMPLETED"

