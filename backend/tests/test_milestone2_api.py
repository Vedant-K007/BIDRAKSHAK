"""Milestone 2 tests: FastAPI startup, Alembic migrations, Auth, Profile, Analyses, Documents, System."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import fitz
import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app.models  # noqa: F401
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.models.audit_event import AuditEvent


def _make_valid_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Synthetic Tender PDF for Milestone 2 API Test")
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def test_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_bidrakshak.db"
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)

    test_db_url = os.getenv("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    monkeypatch.setenv("STORAGE_PATH", str(storage_dir))
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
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

    yield app, session_factory, storage_dir

    await engine.dispose()
    get_settings.cache_clear()


def test_alembic_migrations_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mig_db = tmp_path / "alembic_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{mig_db.as_posix()}")
    get_settings.cache_clear()

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    get_settings.cache_clear()


@pytest.mark.anyio
async def test_system_health_readiness_swagger_and_model_status(test_app) -> None:
    app, _, _ = test_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        h = await client.get("/api/v1/system/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"

        r = await client.get("/api/v1/system/readiness")
        assert r.status_code in (200, 503)

        m = await client.get("/api/v1/system/model-status")
        assert m.status_code == 200
        assert m.json()["model_id"] == "bharatgenai/Patram1.5-7B"
        assert m.json()["state"] in ("PATRAM_CONNECTED", "PATRAM_UNAVAILABLE")

        docs = await client.get("/docs")
        assert docs.status_code == 200
        openapi = await client.get("/openapi.json")
        assert openapi.status_code == 200
        assert "/api/v1/auth/login" in openapi.json()["paths"]


@pytest.mark.anyio
async def test_auth_lifecycle_and_protected_endpoints(test_app) -> None:
    app, _, _ = test_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Unauthenticated request rejected
        me_unauth = await client.get("/api/v1/auth/me")
        assert me_unauth.status_code == 401

        # Register
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "msme@example.com", "password": "StrongPassword123", "full_name": "Asha Enterprises"},
        )
        assert reg.status_code == 201
        assert "hashed_password" not in reg.json()

        # Duplicate email -> 409
        dup = await client.post(
            "/api/v1/auth/register",
            json={"email": "msme@example.com", "password": "StrongPassword123", "full_name": "Dup"},
        )
        assert dup.status_code == 409

        # Invalid login -> 401
        bad_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "msme@example.com", "password": "WrongPassword"},
        )
        assert bad_login.status_code == 401

        # Valid login
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": "msme@example.com", "password": "StrongPassword123"},
        )
        assert login.status_code == 200
        tokens = login.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        # /me
        me = await client.get("/api/v1/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["email"] == "msme@example.com"

        # Refresh token rotation
        ref = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert ref.status_code == 200
        new_tokens = ref.json()

        # Old refresh token is revoked
        old_ref = await client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert old_ref.status_code == 401

        # Logout revokes new refresh token
        out = await client.post("/api/v1/auth/logout", json={"refresh_token": new_tokens["refresh_token"]})
        assert out.status_code == 204
        after_out = await client.post("/api/v1/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]})
        assert after_out.status_code == 401


@pytest.mark.anyio
async def test_profile_analyses_ownership_documents_and_audit_retention(test_app) -> None:
    app, session_factory, storage_dir = test_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # User 1
        await client.post(
            "/api/v1/auth/register",
            json={"email": "u1@example.com", "password": "Password1234", "full_name": "User One"},
        )
        u1_token = (await client.post("/api/v1/auth/login", json={"email": "u1@example.com", "password": "Password1234"})).json()["access_token"]
        h1 = {"Authorization": f"Bearer {u1_token}"}

        # User 2
        await client.post(
            "/api/v1/auth/register",
            json={"email": "u2@example.com", "password": "Password1234", "full_name": "User Two"},
        )
        u2_token = (await client.post("/api/v1/auth/login", json={"email": "u2@example.com", "password": "Password1234"})).json()["access_token"]
        h2 = {"Authorization": f"Bearer {u2_token}"}

        # Business profile
        prof = await client.put(
            "/api/v1/users/profile",
            headers=h1,
            json={"business_name": "Sahyadri Systems Pvt Ltd", "udyam_registration_number": "UDYAM-MH-01-0001234"},
        )
        assert prof.status_code == 200
        assert "does not automatically grant" in prof.json()["eligibility_note"].lower()

        # Create Analysis
        a_res = await client.post(
            "/api/v1/analyses",
            headers=h1,
            json={"name": "GeM Workstation Tender", "tender_reference": "GEM/2026/B/999"},
        )
        assert a_res.status_code == 201
        analysis_id = a_res.json()["id"]

        # Ownership check: User 2 gets 403
        forbidden = await client.get(f"/api/v1/analyses/{analysis_id}", headers=h2)
        assert forbidden.status_code == 403

        # List with pagination & status filter
        listed = await client.get("/api/v1/analyses?status=DRAFT&limit=10", headers=h1)
        assert listed.status_code == 200
        assert listed.json()["total"] == 1

        # Upload valid PDF
        pdf_bytes = _make_valid_pdf_bytes()
        up = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("tender.pdf", pdf_bytes, "application/pdf")},
        )
        assert up.status_code == 201
        doc_id = up.json()["id"]
        assert (storage_dir / up.json()["storage_path"]).exists()

        # Duplicate upload -> 409
        dup_up = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("tender.pdf", pdf_bytes, "application/pdf")},
        )
        assert dup_up.status_code == 409

        # Invalid extension -> 415
        bad_ext = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        assert bad_ext.status_code == 415

        # Oversized -> 413
        big = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("big.pdf", b"%PDF-1.4" + b"0" * (2 * 1024 * 1024), "application/pdf")},
        )
        assert big.status_code == 413

        # Path traversal -> 400
        trav = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("../../etc/passwd.pdf", pdf_bytes, "application/pdf")},
        )
        assert trav.status_code == 400

        # Malformed PDF -> 400
        bad_pdf = await client.post(
            f"/api/v1/analyses/{analysis_id}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={"file": ("bad.pdf", b"%PDF-1.4 corrupted", "application/pdf")},
        )
        assert bad_pdf.status_code == 400

        # User 2 cannot access User 1's document
        doc_forbid = await client.get(f"/api/v1/documents/{doc_id}", headers=h2)
        assert doc_forbid.status_code == 403

        # Delete analysis & verify AuditEvent history is retained!
        del_res = await client.delete(f"/api/v1/analyses/{analysis_id}", headers=h1)
        assert del_res.status_code == 204

    async with session_factory() as session:
        events = (await session.execute(select(AuditEvent))).scalars().all()
        event_types = {e.event_type for e in events}
        assert "ANALYSIS_CREATED" in event_types
        assert "DOCUMENT_UPLOADED" in event_types
        assert "ANALYSIS_DELETED" in event_types

