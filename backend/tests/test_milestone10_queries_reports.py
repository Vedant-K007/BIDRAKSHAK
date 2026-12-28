"""Milestone 10 tests: Pre-Bid Query Generator, PDF/JSON/Markdown Report Versioning, and CSV Export Security."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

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
from app.models.audit_event import AuditEvent
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document, DocumentRole
from app.models.tender_requirement import TenderRequirement


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def m10_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m10_test.db"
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

    yield app, session_factory

    app.dependency_overrides.clear()
    await engine.dispose()


async def _register_and_login(client: AsyncClient, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Tester M10"},
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


async def _create_analysis(client: AsyncClient, token: str, name: str = "M10 Tender") -> uuid.UUID:
    res = await client.post(
        "/api/v1/analyses",
        json={"name": name, "tender_reference": "GEM/2026/M10/01", "procuring_department": "NIC"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return uuid.UUID(res.json()["id"])


@pytest.mark.anyio
async def test_prebid_queries_and_reporting_end_to_end(m10_app) -> None:
    app, session_factory = m10_app
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token_a = await _register_and_login(client, "owner_m10@example.com")
        token_b = await _register_and_login(client, "other_m10@example.com")
        analysis_id = await _create_analysis(client, token_a, "Smart Classroom Tender")

        async with session_factory() as db:
            doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.TENDER,
                original_filename="tender.pdf",
                storage_path="/tmp/tender.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="a" * 64,
                page_count=10,
                processing_status="COMPLETED",
            )
            db.add(doc)
            await db.flush()

            # Ambiguous requirement with exact source + page (also test formula-like string in reason for CSV test)
            req_amb = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=doc.id,
                category="EXPERIENCE",
                requirement_key="EXP.aggregation",
                requirement_name="Similar Work Aggregation",
                extracted_value="3 projects",
                source_page=4,
                source_text="Bidder must have completed 3 similar projects of INR 50 Lakh.",
                extraction_status="AMBIGUOUS",
                evidence_type="EXPLICIT",
            )
            # Missing source page/text requirement -> must become NEEDS_REVIEW instead of fabricating
            req_missing_src = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=None,
                category="TECHNICAL",
                requirement_key="TECH.unclear",
                requirement_name="Unclear Hardware Spec",
                extracted_value=None,
                source_page=None,
                source_text=None,
                extraction_status="AMBIGUOUS",
                evidence_type="INFERRED",
            )
            db.add_all([req_amb, req_missing_src])
            await db.flush()

            dec_amb = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_amb.id,
                supporting_evidence_id=None,
                decision="SEND_FOR_REVIEW",
                verification_result="NEEDS_CLARIFICATION",
                reason="=CMD|' /C calc'!A0 Potential formula injection test",
                recommended_action="+SUM(1,2) Verify aggregation rule",
                is_current=True,
            )
            db.add(dec_amb)
            await db.commit()

        # 1. Generate Pre-Bid Queries (twice to verify duplicate prevention)
        res_gen1 = await client.post(
            f"/api/v1/analyses/{analysis_id}/pre-bid-queries/generate",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_gen1.status_code == 200
        queries1 = res_gen1.json()
        assert len(queries1) == 2

        res_gen2 = await client.post(
            f"/api/v1/analyses/{analysis_id}/pre-bid-queries/generate",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_gen2.status_code == 200
        assert len(res_gen2.json()) == 2  # No duplicates

        q_with_src = next(q for q in queries1 if q["source_page"] == 4)
        q_no_src = next(q for q in queries1 if q["source_page"] is None)
        assert q_with_src["review_status"] == "DRAFT"
        assert q_with_src["official_query_deadline"] is None  # Never hallucinated
        assert q_no_src["review_status"] == "NEEDS_REVIEW"

        # 2. Edit, Approve, Mark Submitted, Record Clarification Response
        q_id = q_with_src["id"]
        res_edit = await client.patch(
            f"/api/v1/pre-bid-queries/{q_id}",
            json={"edited_question": "May the 3 similar projects be aggregated?"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_edit.status_code == 200
        assert res_edit.json()["edited_question"] == "May the 3 similar projects be aggregated?"

        res_app = await client.post(
            f"/api/v1/pre-bid-queries/{q_id}/approve",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_app.status_code == 200
        assert res_app.json()["review_status"] == "APPROVED"

        res_sub = await client.post(
            f"/api/v1/pre-bid-queries/{q_id}/mark-submitted",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_sub.status_code == 200
        assert res_sub.json()["review_status"] == "SUBMITTED"

        res_resp = await client.post(
            f"/api/v1/pre-bid-queries/{q_id}/responses",
            json={
                "response_text": "Each project must independently be INR 50 Lakh; no aggregation.",
                "response_source": "Pre-Bid Minutes dated 2026-12-28",
                "resolves_ambiguity": True,
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_resp.status_code == 200
        assert res_resp.json()["resolves_ambiguity"] is True

        # 3. Generate PDF Report v1 and JSON Report v2 (verify versioning & no internal storage_path exposed)
        res_pdf = await client.post(
            f"/api/v1/analyses/{analysis_id}/reports/generate",
            json={"report_format": "PDF"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_pdf.status_code == 201
        pdf_rep = res_pdf.json()
        assert pdf_rep["report_version"] == 1
        assert pdf_rep["generation_status"] == "COMPLETED"
        assert "storage_path" not in pdf_rep
        assert pdf_rep["snapshot_json"]["executive_summary"]["tender_title"] == "Smart Classroom Tender"

        res_json = await client.post(
            f"/api/v1/analyses/{analysis_id}/reports/generate",
            json={"report_format": "JSON"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_json.status_code == 201
        assert res_json.json()["report_version"] == 2

        # Download PDF and check %PDF signature
        res_dl = await client.get(
            f"/api/v1/reports/{pdf_rep['id']}/download",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_dl.status_code == 200
        assert res_dl.content[:4] == b"%PDF"

        # 4. CSV Export + Formula-Injection Protection
        res_csv = await client.get(
            f"/api/v1/analyses/{analysis_id}/exports/compliance.csv",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_csv.status_code == 200
        csv_text = res_csv.content.decode("utf-8")
        assert "'=CMD|" in csv_text
        assert "'+SUM(1,2)" in csv_text

        # 5. Cross-user 403 ownership checks
        assert (
            await client.get(
                f"/api/v1/analyses/{analysis_id}/pre-bid-queries",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/reports/{pdf_rep['id']}/download",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/analyses/{analysis_id}/exports/compliance.csv",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403

        # Audit events recorded
        async with session_factory() as db:
            audits = (
                await db.execute(
                    select(AuditEvent).where(
                        AuditEvent.event_type.in_(
                            ["PREBID_QUERIES_GENERATED", "REPORT_GENERATED", "REPORT_DOWNLOADED"]
                        )
                    )
                )
            ).scalars().all()
            assert len(audits) >= 3

