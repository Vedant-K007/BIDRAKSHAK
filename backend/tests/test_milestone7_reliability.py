"""Milestone 7 tests: Zero Silent Errors reliability engine, rules, overrides, and evaluation."""

from __future__ import annotations

import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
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
from app.models.corrigendum import Corrigendum
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.inference_output import RawInferenceOutput
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def reliability_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m7_test.db"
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
        json={"email": email, "password": "Password123!", "full_name": "Tester"},
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


async def _create_analysis(client: AsyncClient, token: str, name: str = "M7 Tender") -> uuid.UUID:
    res = await client.post(
        "/api/v1/analyses",
        json={"name": name, "tender_reference": "GEM/2026/M7/01", "procuring_department": "DTE"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return uuid.UUID(res.json()["id"])


@pytest.mark.anyio
async def test_12_reliability_evaluation_cases_and_safeguards(reliability_app) -> None:
    app, session_factory = reliability_app
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token_a = await _register_and_login(client, "owner_m7@example.com")
        token_b = await _register_and_login(client, "other_m7@example.com")
        analysis_id = await _create_analysis(client, token_a, "Reliability Eval Tender")

        async with session_factory() as db:
            tender_doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.TENDER,
                original_filename="tender.pdf",
                storage_path="/tmp/tender.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="a" * 64,
                page_count=2,
                processing_status="COMPLETED",
            )
            support_doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.FINANCIAL_STATEMENT,
                original_filename="turnover.pdf",
                storage_path="/tmp/turnover.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="b" * 64,
                page_count=1,
                processing_status="COMPLETED",
            )
            db.add_all([tender_doc, support_doc])
            await db.flush()

            # Case 10 & 11: One unreadable page + one failed raw inference output
            p_ok = DocumentPage(
                document_id=tender_doc.id,
                page_number=1,
                image_path="/tmp/p1.png",
                width_px=595,
                height_px=842,
                is_readable=True,
            )
            p_bad = DocumentPage(
                document_id=tender_doc.id,
                page_number=2,
                image_path="/tmp/p2.png",
                width_px=595,
                height_px=842,
                is_readable=False,
            )
            db.add_all([p_ok, p_bad])
            await db.flush()

            raw_fail = RawInferenceOutput(
                document_page_id=p_bad.id,
                model_id="bharatgenai/Patram1.5-7B",
                backend="local",
                prompt_text="Extract tender",
                raw_output="",
                status="failed",
                error_message="CUDA out of memory",
            )
            db.add(raw_fail)

            # Case 7: Contradictory business names across supporting evidence
            ev_valid = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=support_doc.id,
                doc_category="FINANCIAL_STATEMENT",
                page_number=1,
                extracted_text="Average Annual Turnover: INR 2.00 Crore",
                extraction_status="EXTRACTED",
                validation_status="VALID",
                extracted_fields={"business_name": "Alpha Tech Pvt Ltd"},
            )
            ev_expired = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=support_doc.id,
                doc_category="GST_CERTIFICATE",
                page_number=1,
                extracted_text="GSTIN 27ABCDE1234F1Z5 valid upto 2024-01-01",
                valid_until_raw="2024-01-01",
                currency_status="EXPIRED",
                extraction_status="EXTRACTED",
                validation_status="VALID",
                extracted_fields={
                    "business_name": "Beta Enterprises LLP",
                    "expiry_date": "2024-01-01",
                },
            )
            ev_empty = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=support_doc.id,
                doc_category="TECHNICAL_DOCUMENT",
                page_number=1,
                extracted_text="",
                extraction_status="NOT_FOUND",
                validation_status="UNVERIFIED",
                extracted_fields={},
            )
            db.add_all([ev_valid, ev_expired, ev_empty])
            await db.flush()

            now = datetime.now(timezone.utc)

            # Case 1: Valid supported requirement (subject to global contradiction/readability checks)
            req_valid = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="FINANCIAL_ELIGIBILITY",
                requirement_key="FINANCIAL_ELIGIBILITY.turnover",
                requirement_name="Minimum Annual Turnover",
                extracted_value="INR 1.50 Crore",
                source_page=1,
                source_text="Minimum Annual Turnover: INR 1.50 Crore",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
                created_at=now - timedelta(hours=2),
                updated_at=now - timedelta(hours=2),
            )
            # Case 2: Unsupported ACCEPT (no supporting evidence at all)
            req_unsupported = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="EMD_AND_SECURITY",
                requirement_key="EMD.amount",
                requirement_name="EMD Deposit Proof",
                extracted_value="INR 1,00,000",
                source_page=1,
                source_text="EMD of INR 1,00,000 required",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            # Case 3: Invalid out-of-bounds source page reference (page 99 > page_count 2)
            req_bad_page = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="TECHNICAL",
                requirement_key="TECH.spec",
                requirement_name="Technical Spec Compliance",
                extracted_value="ISO 9001",
                source_page=99,
                source_text="Must hold ISO 9001",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            # Case 4 & 5: Empty supporting evidence text / mismatch
            req_empty_ev = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="TECHNICAL",
                requirement_key="TECH.iso",
                requirement_name="ISO Certificate",
                extracted_value="ISO 27001",
                source_page=1,
                source_text="ISO 27001 required",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            # Case 6: Inferred / ambiguous tender clause
            req_inferred = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="EXPERIENCE",
                requirement_key="EXP.similar",
                requirement_name="Similar Work Definition",
                extracted_value="Similar IT supply",
                source_page=1,
                source_text="Similar IT hardware supply",
                extraction_status="AMBIGUOUS",
                evidence_type="INFERRED",
            )
            # Case 8: Expired certificate
            req_expired = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="MANDATORY_DOCUMENTS",
                requirement_key="DOC.gst",
                requirement_name="Valid GST Certificate",
                extracted_value="Valid GST",
                source_page=1,
                source_text="Bidder must hold valid GST certificate",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            db.add_all(
                [req_valid, req_unsupported, req_bad_page, req_empty_ev, req_inferred, req_expired]
            )
            await db.flush()

            # Case 9: Corrigendum newer than decision -> stale decision
            corr = Corrigendum(
                analysis_id=analysis_id,
                document_id=tender_doc.id,
                corrigendum_number=1,
                issued_date_raw="2026-12-29",
                created_at=now + timedelta(minutes=10),
            )
            db.add(corr)

            dec_valid = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_valid.id,
                supporting_evidence_id=ev_valid.id,
                decision="ACCEPT",
                reason="Turnover verified",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            dec_unsupported = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_unsupported.id,
                supporting_evidence_id=None,
                decision="ACCEPT",
                reason="Claimed supported without doc",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            dec_bad_page = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_bad_page.id,
                supporting_evidence_id=ev_valid.id,
                decision="ACCEPT",
                reason="Page 99",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            dec_empty_ev = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_empty_ev.id,
                supporting_evidence_id=ev_empty.id,
                decision="ACCEPT",
                reason="Empty ev",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            dec_inferred = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_inferred.id,
                supporting_evidence_id=ev_valid.id,
                decision="ACCEPT",
                reason="Inferred",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            dec_expired = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_expired.id,
                supporting_evidence_id=ev_expired.id,
                decision="ACCEPT",
                reason="Expired cert",
                is_current=True,
                created_at=now - timedelta(hours=1),
            )
            db.add_all(
                [
                    dec_valid,
                    dec_unsupported,
                    dec_bad_page,
                    dec_empty_ev,
                    dec_inferred,
                    dec_expired,
                ]
            )
            await db.commit()

        # Run reliability validation endpoint
        res_val = await client.post(
            f"/api/v1/analyses/{analysis_id}/reliability/validate",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_val.status_code == 200
        dash = res_val.json()

        assert dash["total_decisions_validated"] == 6
        # Zero silent errors: none of the 6 unsafe ACCEPTs should remain ACCEPT
        assert dash["accept_count"] == 0
        assert dash["unsupported_accept_blocked"] >= 1
        assert dash["invalid_source_references"] >= 1
        assert dash["contradictions_detected"] >= 1
        assert dash["stale_decisions_identified"] >= 1
        assert dash["unresolved_critical_findings"] >= 1

        # List findings and verify standardized reason codes
        res_findings = await client.get(
            f"/api/v1/analyses/{analysis_id}/reliability/findings",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_findings.status_code == 200
        findings = res_findings.json()
        codes = {f["reason_code"] for f in findings}
        assert "UNSUPPORTED_ACCEPTANCE" in codes
        assert "PAGE_REFERENCE_MISMATCH" in codes
        assert "CONTRADICTORY_EVIDENCE" in codes
        assert "EXPIRED_CERTIFICATE" in codes
        assert "STALE_COMPLIANCE_DECISION" in codes
        assert "UNREADABLE_DOCUMENT" in codes
        assert "MODEL_INFERENCE_FAILURE" in codes
        assert "UNSUPPORTED_INFERENCE" in codes

        # Cross-user ownership protection
        res_forbidden = await client.get(
            f"/api/v1/analyses/{analysis_id}/reliability/dashboard",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_forbidden.status_code == 403

        # Resolve a finding
        first_finding_id = findings[0]["id"]
        res_resolve = await client.post(
            f"/api/v1/reliability/findings/{first_finding_id}/resolve",
            json={"resolution_note": "Verified manually by procurement lead"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_resolve.status_code == 200
        assert res_resolve.json()["resolution_status"] == "RESOLVED"

        # Provenance & Human Override (must preserve system decision)
        res_prov = await client.get(
            f"/api/v1/analyses/{analysis_id}/reliability/provenance",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_prov.status_code == 200
        prov_rows = res_prov.json()
        assert len(prov_rows) == 6
        target_dec_id = prov_rows[0]["decision_id"]
        original_validated = prov_rows[0]["validated_decision"]

        res_override = await client.post(
            f"/api/v1/reliability/decisions/{target_dec_id}/override",
            json={
                "override_decision": "SEND_FOR_REVIEW",
                "override_reason": "Escalated to tender committee for final sign-off",
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_override.status_code == 200
        overridden = res_override.json()
        assert overridden["validated_decision"] == original_validated
        assert overridden["human_override_decision"] == "SEND_FOR_REVIEW"

        # Verify audit events recorded
        async with session_factory() as db:
            audits = (
                await db.execute(
                    select(AuditEvent).where(
                        AuditEvent.event_type.in_(
                            [
                                "RELIABILITY_VALIDATION_COMPLETED",
                                "RELIABILITY_FINDING_RESOLVED",
                                "RELIABILITY_HUMAN_OVERRIDE",
                            ]
                        )
                    )
                )
            ).scalars().all()
            assert len(audits) >= 3
