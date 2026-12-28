"""Milestone 6 tests: bidder evidence extraction, matching, validators, review, and re-analysis."""

from __future__ import annotations

import os
import sys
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
from app.models.compliance_decision import ComplianceDecision


def _pdf_with_lines(lines: list[str]) -> bytes:
    doc = fitz.open()
    p = doc.new_page(width=595, height=842)
    y = 60
    for line in lines:
        p.insert_text((50, y), line)
        y += 20
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def compliance_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m6_test.db"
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

    yield app, session_factory

    await engine.dispose()
    get_settings.cache_clear()


@pytest.mark.anyio
async def test_compliance_matching_validators_review_and_reanalysis(compliance_app) -> None:
    app, session_factory = compliance_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        await client.post(
            "/api/v1/auth/register",
            json={"email": "c1@msme.in", "password": "Password1234", "full_name": "C1"},
        )
        t1 = (await client.post("/api/v1/auth/login", json={"email": "c1@msme.in", "password": "Password1234"})).json()["access_token"]
        h1 = {"Authorization": f"Bearer {t1}"}

        await client.post(
            "/api/v1/auth/register",
            json={"email": "c2@msme.in", "password": "Password1234", "full_name": "C2"},
        )
        t2 = (await client.post("/api/v1/auth/login", json={"email": "c2@msme.in", "password": "Password1234"})).json()["access_token"]
        h2 = {"Authorization": f"Bearer {t2}"}

        aid = (await client.post("/api/v1/analyses", headers=h1, json={"name": "M6 Compliance Tender"})).json()["id"]

        # 1. Upload tender & run synthetic fixture extraction
        await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "TENDER"},
            files={
                "file": (
                    "tender.pdf",
                    _pdf_with_lines([
                        "GOVERNMENT TENDER NOTICE - SYNTHETIC TEST FIXTURE",
                        "Tender Title: Supply & Installation of 50 Desktop Workstations",
                        "Tender Reference No.: GEM/2026/B/SYNTHETIC/00421",
                        "Bid Submission Deadline: 15-01-2027 at 15:00 HRS IST",
                        "EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam)",
                        "Minimum Average Annual Turnover: INR 1.50 Crore",
                        "Similar Work: 2 completed IT hardware orders >= INR 40,00,000",
                    ]),
                    "application/pdf",
                )
            },
        )
        await client.post(f"/api/v1/analyses/{aid}/process", headers=h1, json={"use_synthetic_fixture": True})

        # 2. Upload bidder supporting documents
        # Valid turnover >= INR 1.50 Crore for FY 2023-24, 2024-25, 2025-26
        await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "FINANCIAL_STATEMENT"},
            files={
                "file": (
                    "turnover.pdf",
                    _pdf_with_lines([
                        "CA Turnover Certificate",
                        "Average Annual Turnover: INR 1.80 Crore",
                        "Financial Years: FY 2023-24, 2024-25, 2025-26",
                    ]),
                    "application/pdf",
                )
            },
        )
        # Valid Udyam certificate
        await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "COMPANY_REGISTRATION"},
            files={
                "file": (
                    "udyam.pdf",
                    _pdf_with_lines(["Udyam Registration Certificate", "UDYAM-MH-26-0001122"]),
                    "application/pdf",
                )
            },
        )
        # Experience certificate below INR 40,00,000 threshold
        await client.post(
            f"/api/v1/analyses/{aid}/documents",
            headers=h1,
            data={"doc_role": "EXPERIENCE_CERTIFICATE"},
            files={
                "file": (
                    "exp_low.pdf",
                    _pdf_with_lines(["Work Completion Certificate", "Status: Completed", "Order Value: INR 25,00,000"]),
                    "application/pdf",
                )
            },
        )

        # 3. Run Compliance Analysis (synthetic fixture mode)
        comp_job = await client.post(
            f"/api/v1/analyses/{aid}/compliance/run",
            headers=h1,
            json={"use_synthetic_fixture": True},
        )
        assert comp_job.status_code == 202
        assert (await client.get(f"/api/v1/jobs/{comp_job.json()['id']}", headers=h1)).json()["status"] == "COMPLETED"

        summary = (await client.get(f"/api/v1/analyses/{aid}/compliance/summary", headers=h1)).json()
        assert summary["total_requirements"] > 0
        assert summary["accepted_count"] >= 2
        assert summary["review_count"] >= 1
        assert summary["abstained_count"] >= 1

        matrix = (await client.get(f"/api/v1/analyses/{aid}/compliance", headers=h1)).json()
        by_key = {r["requirement_key"]: r for r in matrix}

        assert by_key["FINANCIAL_ELIGIBILITY.minimum_annual_turnover"]["decision"] == "ACCEPT"
        assert by_key["EMD_SECURITY.emd_amount"]["decision"] == "ACCEPT"
        assert by_key["EXPERIENCE_ELIGIBILITY.min_project_value"]["decision"] == "SEND_FOR_REVIEW"
        assert by_key["EXPERIENCE_ELIGIBILITY.min_project_value"]["verification_result"] == "PROJECT_VALUE_BELOW_THRESHOLD"
        assert by_key["FINANCIAL_ELIGIBILITY.net_worth_requirements"]["decision"] == "ABSTAIN"

        # 4. Manual review preserves original decision
        exp_dec_id = by_key["EXPERIENCE_ELIGIBILITY.min_project_value"]["id"]
        rev = await client.post(
            f"/api/v1/compliance/decisions/{exp_dec_id}/review",
            headers=h1,
            json={"decision": "SEND_FOR_REVIEW", "user_review_note": "Confirmed shortfall; ask bidder for larger project."},
        )
        assert rev.status_code == 200
        assert rev.json()["verification_result"] == "MANUALLY_REVIEWED"

        async with session_factory() as s:
            all_decs = (await s.execute(select(ComplianceDecision))).scalars().all()
            assert any(not d.is_current for d in all_decs)

        # 5. Cross-user access denied
        assert (await client.get(f"/api/v1/analyses/{aid}/compliance", headers=h2)).status_code == 403
        assert (await client.get(f"/api/v1/analyses/{aid}/evidence", headers=h2)).status_code == 403

