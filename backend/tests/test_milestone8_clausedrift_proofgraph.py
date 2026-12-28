"""Milestone 8 tests: ClauseDrift versioning/diffing/re-evaluation and ProofGraph traceability."""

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
from app.models.evidence_match import EvidenceRequirementMatch
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def m8_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m8_test.db"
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
        json={"email": email, "password": "Password123!", "full_name": "Tester M8"},
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


async def _create_analysis(client: AsyncClient, token: str, name: str = "M8 Tender") -> uuid.UUID:
    res = await client.post(
        "/api/v1/analyses",
        json={"name": name, "tender_reference": "GEM/2026/M8/01", "procuring_department": "NIC"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return uuid.UUID(res.json()["id"])


@pytest.mark.anyio
async def test_clausedrift_and_proofgraph_end_to_end(m8_app) -> None:
    app, session_factory = m8_app
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token_a = await _register_and_login(client, "owner_m8@example.com")
        token_b = await _register_and_login(client, "other_m8@example.com")
        analysis_id = await _create_analysis(client, token_a, "Cloud Server Tender")

        async with session_factory() as db:
            tender_doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.TENDER,
                original_filename="original_tender.pdf",
                storage_path="/tmp/original_tender.pdf",
                mime_type="application/pdf",
                file_size_bytes=2048,
                sha256="1" * 64,
                page_count=5,
                processing_status="COMPLETED",
            )
            corr_doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.CORRIGENDUM,
                original_filename="corrigendum_1.pdf",
                storage_path="/tmp/corrigendum_1.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="2" * 64,
                page_count=2,
                processing_status="COMPLETED",
            )
            support_doc = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.FINANCIAL_STATEMENT,
                original_filename="ca_turnover.pdf",
                storage_path="/tmp/ca_turnover.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="3" * 64,
                page_count=1,
                processing_status="COMPLETED",
            )
            db.add_all([tender_doc, corr_doc, support_doc])
            await db.flush()

            req_emd = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="EMD_AND_SECURITY",
                requirement_key="EMD.amount",
                requirement_name="EMD Deposit",
                extracted_value="INR 1,00,000",
                source_page=2,
                source_text="Earnest Money Deposit (EMD) of INR 1,00,000 is mandatory.",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            req_turnover = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=tender_doc.id,
                category="FINANCIAL_ELIGIBILITY",
                requirement_key="FINANCIAL.turnover",
                requirement_name="Minimum Annual Turnover",
                extracted_value="INR 1.50 Crore",
                source_page=3,
                source_text="Minimum annual turnover of INR 1.50 Crore over last 3 years.",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            db.add_all([req_emd, req_turnover])
            await db.flush()

            ev_turnover = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=support_doc.id,
                doc_category="FINANCIAL_STATEMENT",
                page_number=1,
                extracted_text="Certified Annual Turnover: INR 1.80 Crore",
                extraction_status="EXTRACTED",
                validation_status="VALID",
                extracted_fields={"annual_turnover": "INR 1.80 Crore"},
            )
            db.add(ev_turnover)
            await db.flush()

            match_turnover = EvidenceRequirementMatch(
                analysis_id=analysis_id,
                requirement_id=req_turnover.id,
                supporting_evidence_id=ev_turnover.id,
                match_reason="CA certificate proves INR 1.80 Crore >= INR 1.50 Crore.",
                is_relevant=True,
            )
            dec_turnover = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_turnover.id,
                supporting_evidence_id=ev_turnover.id,
                decision="ACCEPT",
                verification_result="FINANCIAL_ELIGIBILITY_PASSED",
                reason="Turnover requirement satisfied.",
                is_current=True,
            )
            db.add_all([match_turnover, dec_turnover])
            await db.commit()

            tender_doc_id = str(tender_doc.id)
            corr_doc_id = str(corr_doc.id)
            req_turnover_id = str(req_turnover.id)
            ev_turnover_id = str(ev_turnover.id)
            dec_turnover_id = str(dec_turnover.id)

        # 1. Register original version v1.0
        res_v1 = await client.post(
            f"/api/v1/analyses/{analysis_id}/clausedrift/versions",
            json={
                "document_id": tender_doc_id,
                "version_identifier": "v1.0",
                "version_type": "ORIGINAL_TENDER",
                "clauses": [
                    {
                        "clause_number": "1.1",
                        "clause_heading": "EMD",
                        "original_text": "Earnest Money Deposit (EMD) of INR 1,00,000 is mandatory.",
                        "source_page": 2,
                    },
                    {
                        "clause_number": "2.1",
                        "clause_heading": "Turnover",
                        "original_text": "Minimum annual turnover of INR 1.50 Crore over last 3 years.",
                        "source_page": 3,
                    },
                    {
                        "clause_number": "3.1",
                        "clause_heading": "Jurisdiction",
                        "original_text": "All disputes shall be subject to Delhi courts jurisdiction only.",
                        "source_page": 4,
                    },
                    {
                        "clause_number": "4.1",
                        "clause_heading": "Legacy Inspection",
                        "original_text": "Pre-dispatch physical inspection at factory is required.",
                        "source_page": 5,
                    },
                    {
                        "clause_number": "5.1",
                        "clause_heading": "Warranty",
                        "original_text": "Hardware warranty shall remain 3 years onsite.",
                        "source_page": 5,
                    },
                ],
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_v1.status_code == 201
        v1_id = res_v1.json()["id"]
        assert res_v1.json()["clause_count"] == 5

        # 2. Register corrigendum version v1.1-CORR1 (covers MODIFIED, UNCHANGED, RENUMBERED, ADDED, REMOVED)
        res_v2 = await client.post(
            f"/api/v1/analyses/{analysis_id}/clausedrift/versions",
            json={
                "document_id": corr_doc_id,
                "version_identifier": "v1.1-CORR1",
                "version_type": "CORRIGENDUM",
                "previous_version_id": v1_id,
                "supersession_note": "Corrigendum 1 supersedes earlier turnover and EMD clauses.",
                "clauses": [
                    {
                        "clause_number": "1.1",
                        "clause_heading": "EMD",
                        "original_text": "Earnest Money Deposit (EMD) of INR 2,00,000 is mandatory.",
                        "source_page": 1,
                    },
                    {
                        "clause_number": "2.1",
                        "clause_heading": "Turnover",
                        "original_text": "Minimum annual turnover of INR 3.00 Crore over last 3 years.",
                        "source_page": 1,
                    },
                    {
                        "clause_number": "3.1",
                        "clause_heading": "Jurisdiction",
                        "original_text": "All disputes shall be subject to Delhi courts jurisdiction only.",
                        "source_page": 2,
                    },
                    {
                        "clause_number": "5.2",
                        "clause_heading": "Warranty",
                        "original_text": "Hardware warranty shall remain 3 years onsite.",
                        "source_page": 2,
                    },
                    {
                        "clause_number": "6.1",
                        "clause_heading": "Submission Deadline",
                        "original_text": "Bid submission deadline extended to 2027-01-15.",
                        "source_page": 2,
                    },
                ],
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_v2.status_code == 201
        v2_id = res_v2.json()["id"]

        # 3. Compare v1.0 vs v1.1-CORR1
        res_cmp = await client.post(
            f"/api/v1/analyses/{analysis_id}/clausedrift/compare",
            json={"base_version_id": v1_id, "target_version_id": v2_id},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_cmp.status_code == 200
        diffs = res_cmp.json()
        classifications = {d["change_classification"] for d in diffs}
        assert {"MODIFIED", "UNCHANGED", "RENUMBERED", "ADDED", "REMOVED"}.issubset(classifications)

        turnover_diff = next(d for d in diffs if d["impacted_category"] == "TURNOVER")
        assert turnover_diff["stale_decision_flagged"] is True
        assert turnover_diff["affected_requirement_id"] == req_turnover_id

        # 4. Re-evaluate affected turnover decision (must NOT keep stale ACCEPT)
        res_reeval = await client.post(
            f"/api/v1/clausedrift/diffs/{turnover_diff['id']}/reevaluate",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_reeval.status_code == 200
        assert res_reeval.json()["review_status"] == "RE_EVALUATED"
        assert res_reeval.json()["stale_decision_flagged"] is False

        # Verify old ComplianceDecision was preserved with is_current=False
        async with session_factory() as db:
            old_dec = (
                await db.execute(
                    select(ComplianceDecision).where(ComplianceDecision.id == uuid.UUID(dec_turnover_id))
                )
            ).scalar_one()
            assert old_dec.is_current is False

        # 5. Ambiguous precedence test
        res_amb_v = await client.post(
            f"/api/v1/analyses/{analysis_id}/clausedrift/versions",
            json={
                "document_id": corr_doc_id,
                "version_identifier": "v1.2-AMBIG",
                "version_type": "AMENDMENT",
                "supersession_note": "Unclear whether this contradicts Corrigendum 1",
                "clauses": [
                    {
                        "clause_number": "2.1",
                        "clause_heading": "Turnover",
                        "original_text": "Minimum annual turnover of INR 2.50 Crore.",
                        "source_page": 2,
                    }
                ],
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_amb_v.status_code == 201
        assert res_amb_v.json()["precedence_status"] == "AMBIGUOUS"

        # 6. ProofGraph checks
        res_pg = await client.get(
            f"/api/v1/analyses/{analysis_id}/proofgraph",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_pg.status_code == 200
        pg = res_pg.json()
        assert pg["node_count"] >= 10
        assert pg["edge_count"] >= 8
        node_types = {n["node_type"] for n in pg["nodes"]}
        assert {"TENDER_DOCUMENT", "TENDER_CLAUSE", "REQUIREMENT", "EVIDENCE", "COMPLIANCE_DECISION"}.issubset(
            node_types
        )
        edge_types = {e["relationship_type"] for e in pg["edges"]}
        assert "AMENDED_BY" in edge_types
        assert "PRODUCED_DECISION" in edge_types

        # Requirement & Evidence subgraphs
        res_req_pg = await client.get(
            f"/api/v1/analyses/{analysis_id}/proofgraph/requirements/{req_turnover_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_req_pg.status_code == 200
        assert res_req_pg.json()["node_count"] >= 3

        res_ev_pg = await client.get(
            f"/api/v1/analyses/{analysis_id}/proofgraph/evidence/{ev_turnover_id}",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_ev_pg.status_code == 200
        assert res_ev_pg.json()["node_count"] >= 2

        # Cross-user 403 ownership check
        res_forbid_cd = await client.get(
            f"/api/v1/analyses/{analysis_id}/clausedrift/versions",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_forbid_cd.status_code == 403
        res_forbid_pg = await client.get(
            f"/api/v1/analyses/{analysis_id}/proofgraph",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_forbid_pg.status_code == 403

        # Audit events recorded
        async with session_factory() as db:
            audits = (
                await db.execute(
                    select(AuditEvent).where(
                        AuditEvent.event_type.in_(
                            [
                                "TENDER_VERSION_CREATED",
                                "CLAUSEDRIFT_COMPARISON_COMPLETED",
                                "CLAUSEDRIFT_REEVALUATION_COMPLETED",
                                "PROOFGRAPH_GENERATED",
                            ]
                        )
                    )
                )
            ).scalars().all()
            assert len(audits) >= 4

