"""Milestone 9 tests: Similar-Work Solver, Knockout-First Screening, and Contradiction Radar."""

from __future__ import annotations

import os
import sys
import uuid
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
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document, DocumentRole
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement


@pytest.fixture()
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture()
async def m9_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "m9_test.db"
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
        json={"email": email, "password": "Password123!", "full_name": "Tester M9"},
    )
    res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert res.status_code == 200
    return res.json()["access_token"]


async def _create_analysis(client: AsyncClient, token: str, name: str = "M9 Tender") -> uuid.UUID:
    res = await client.post(
        "/api/v1/analyses",
        json={"name": name, "tender_reference": "GEM/2026/M9/01", "procuring_department": "NIC"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 201
    return uuid.UUID(res.json()["id"])


@pytest.mark.anyio
async def test_milestone9_similar_work_knockout_and_contradictions(m9_app) -> None:
    app, session_factory = m9_app
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token_a = await _register_and_login(client, "owner_m9@example.com")
        token_b = await _register_and_login(client, "other_m9@example.com")
        analysis_id = await _create_analysis(client, token_a, "Data Center Supply Tender")

        async with session_factory() as db:
            doc_tender = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.TENDER,
                original_filename="tender.pdf",
                storage_path="/tmp/tender.pdf",
                mime_type="application/pdf",
                file_size_bytes=1024,
                sha256="a" * 64,
                page_count=4,
                processing_status="COMPLETED",
            )
            doc_gst = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.GST_CERTIFICATE,
                original_filename="gst.pdf",
                storage_path="/tmp/gst.pdf",
                mime_type="application/pdf",
                file_size_bytes=512,
                sha256="b" * 64,
                page_count=1,
                processing_status="COMPLETED",
            )
            doc_fin = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.FINANCIAL_STATEMENT,
                original_filename="turnover.pdf",
                storage_path="/tmp/turnover.pdf",
                mime_type="application/pdf",
                file_size_bytes=512,
                sha256="c" * 64,
                page_count=1,
                processing_status="COMPLETED",
            )
            doc_exp = Document(
                analysis_id=analysis_id,
                doc_role=DocumentRole.EXPERIENCE_CERTIFICATE,
                original_filename="exp_certs.pdf",
                storage_path="/tmp/exp_certs.pdf",
                mime_type="application/pdf",
                file_size_bytes=512,
                sha256="d" * 64,
                page_count=3,
                processing_status="COMPLETED",
            )
            db.add_all([doc_tender, doc_gst, doc_fin, doc_exp])
            await db.flush()

            req_exp = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=doc_tender.id,
                category="EXPERIENCE",
                requirement_key="EXP.similar_work",
                requirement_name="Similar Work Experience",
                extracted_value="2 completed projects of INR 1.00 Crore each in last 3 years",
                source_page=2,
                source_text=(
                    "Bidder must have 2 completed projects of data center server supply "
                    "worth at least INR 1.00 Crore each during last 3 years for Government/PSU."
                ),
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            req_disq = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=doc_tender.id,
                category="LEGAL_ADMIN",
                requirement_key="LEGAL.blacklist",
                requirement_name="Non-Blacklisting Declaration",
                extracted_value="Mandatory",
                source_page=3,
                source_text="Bids without signed non-blacklisting declaration shall be rejected.",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            req_emd = TenderRequirement(
                analysis_id=analysis_id,
                source_document_id=doc_tender.id,
                category="EMD_AND_SECURITY",
                requirement_key="EMD.deposit",
                requirement_name="EMD Payment",
                extracted_value="INR 2,00,000",
                source_page=1,
                source_text="EMD of INR 2,00,000 is required.",
                extraction_status="EXTRACTED",
                evidence_type="EXPLICIT",
            )
            db.add_all([req_exp, req_disq, req_emd])
            await db.flush()

            # Formatting-only variation on business_name ("Alpha Tech Pvt. Ltd." vs "alpha tech private limited")
            # vs genuine conflict on gstin & annual_turnover
            ev_gst = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=doc_gst.id,
                doc_category="GST_CERTIFICATE",
                page_number=1,
                extracted_text="Alpha Tech Pvt. Ltd., GSTIN: 27ABCDE1234F1Z5",
                extraction_status="EXTRACTED",
                validation_status="VALID",
                extracted_fields={
                    "business_name": "Alpha Tech Pvt. Ltd.",
                    "gstin": "27ABCDE1234F1Z5",
                },
            )
            ev_fin = SupportingEvidence(
                analysis_id=analysis_id,
                document_id=doc_fin.id,
                doc_category="FINANCIAL_STATEMENT",
                page_number=1,
                extracted_text="alpha tech private limited, GSTIN: 27ZZZZZ9999Z1Z1",
                extraction_status="EXTRACTED",
                validation_status="VALID",
                extracted_fields={
                    "business_name": "alpha tech private limited",
                    "gstin": "27ZZZZZ9999Z1Z1",
                    "annual_turnover": "INR 2.50 Crore",
                },
            )
            db.add_all([ev_gst, ev_fin])
            await db.flush()

            dec_disq = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_disq.id,
                supporting_evidence_id=None,
                decision="ABSTAIN",
                verification_result="MISSING_EVIDENCE",
                reason="Missing non-blacklisting declaration.",
                is_current=True,
            )
            dec_emd = ComplianceDecision(
                analysis_id=analysis_id,
                requirement_id=req_emd.id,
                supporting_evidence_id=None,
                decision="ABSTAIN",
                verification_result="MISSING_EVIDENCE",
                reason="Missing EMD receipt.",
                is_current=True,
            )
            db.add_all([dec_disq, dec_emd])
            await db.commit()
            doc_exp_id = str(doc_exp.id)

        # 1. Similar-Work Solver: extract 5 edge-case projects and evaluate
        res_ext = await client.post(
            f"/api/v1/analyses/{analysis_id}/similar-work/extract",
            json={
                "projects": [
                    {
                        "document_id": doc_exp_id,
                        "page_number": 1,
                        "project_name": "NIC Data Center Server Supply",
                        "client_name": "NIC",
                        "client_category": "Government",
                        "work_order_number": "WO-101",
                        "project_description": "Data center server supply and rack installation",
                        "completion_date_raw": "2025-11-10",
                        "contract_value_raw": "INR 1.25 Crore",
                        "contract_value_inr": 12500000,
                        "completion_status": "COMPLETED",
                        "work_order_ref": "WO-101",
                        "completion_cert_ref": "CC-101",
                    },
                    {
                        "document_id": doc_exp_id,
                        "page_number": 2,
                        "project_name": "Small LAN Cabling",
                        "client_name": "State PSU",
                        "client_category": "PSU",
                        "work_order_number": "WO-102",
                        "project_description": "Office LAN cabling",
                        "completion_date_raw": "2025-05-01",
                        "contract_value_raw": "INR 40 Lakh",
                        "contract_value_inr": 4000000,
                        "completion_status": "COMPLETED",
                        "work_order_ref": "WO-102",
                        "completion_cert_ref": "CC-102",
                    },
                    {
                        "document_id": doc_exp_id,
                        "page_number": 2,
                        "project_name": "Ongoing Server Migration",
                        "client_name": "Ministry of IT",
                        "client_category": "Government",
                        "work_order_number": "WO-103",
                        "project_description": "Data center server supply",
                        "completion_date_raw": None,
                        "contract_value_raw": "INR 1.50 Crore",
                        "contract_value_inr": 15000000,
                        "completion_status": "ONGOING",
                        "work_order_ref": "WO-103",
                    },
                    {
                        "document_id": doc_exp_id,
                        "page_number": 3,
                        "project_name": "Legacy 2019 Server Supply",
                        "client_name": "NIC",
                        "client_category": "Government",
                        "work_order_number": "WO-104",
                        "project_description": "Data center server supply",
                        "completion_date_raw": "2019-06-01",
                        "contract_value_raw": "INR 1.10 Crore",
                        "contract_value_inr": 11000000,
                        "completion_status": "COMPLETED",
                        "work_order_ref": "WO-104",
                        "completion_cert_ref": "CC-104",
                    },
                    {
                        "document_id": doc_exp_id,
                        "page_number": 3,
                        "project_name": "Missing Cert Server Supply",
                        "client_name": "NIC",
                        "client_category": "Government",
                        "work_order_number": None,
                        "project_description": "Data center server supply",
                        "completion_date_raw": "2025-08-01",
                        "contract_value_raw": "INR 1.30 Crore",
                        "contract_value_inr": 13000000,
                        "completion_status": "COMPLETED",
                        "work_order_ref": None,
                        "completion_cert_ref": None,
                    },
                ]
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_ext.status_code == 200
        assert len(res_ext.json()) == 5

        res_eval = await client.post(
            f"/api/v1/analyses/{analysis_id}/similar-work/evaluate",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_eval.status_code == 200
        sw = res_eval.json()
        assert sw["required_project_count"] == 2
        assert sw["qualified_count"] == 1
        assert sw["aggregation_allowed"] is False
        assert sw["overall_outcome"] != "QUALIFIED"
        statuses = {e["project_name"]: e["qualification_status"] for e in sw["evaluations"]}
        assert statuses["NIC Data Center Server Supply"] == "QUALIFIED"
        assert statuses["Small LAN Cabling"] == "NOT_QUALIFIED"
        assert statuses["Ongoing Server Migration"] == "NOT_QUALIFIED"
        assert statuses["Legacy 2019 Server Supply"] == "NOT_QUALIFIED"
        assert statuses["Missing Cert Server Supply"] == "INSUFFICIENT_EVIDENCE"

        # 2. Contradiction Radar: ignores business_name formatting variation, detects gstin conflict
        res_det = await client.post(
            f"/api/v1/analyses/{analysis_id}/contradictions/detect",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_det.status_code == 200
        contradictions = res_det.json()
        field_keys = {c["field_key"] for c in contradictions}
        assert "gstin" in field_keys
        assert "business_name" not in field_keys

        # 3. Knockout-First Screening: prioritizes P1 DISQUALIFICATION_CLAUSE, EMD, Contradiction
        res_ko = await client.post(
            f"/api/v1/analyses/{analysis_id}/knockout/screen",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_ko.status_code == 200
        ko = res_ko.json()
        assert ko["potential_knockout_risks"] >= 3
        assert ko["findings"][0]["priority_rank"] == 1
        assert ko["findings"][0]["category"] == "DISQUALIFICATION_CLAUSE"

        # Action status update does not overwrite compliance decision
        first_kf_id = ko["findings"][0]["id"]
        res_act = await client.patch(
            f"/api/v1/knockout/findings/{first_kf_id}/action",
            json={"action_status": "RESOLVED"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_act.status_code == 200
        assert res_act.json()["action_status"] == "RESOLVED"
        assert res_act.json()["compliance_decision"] == "ABSTAIN"

        # Review contradiction
        gst_contradiction_id = contradictions[0]["id"]
        res_rev = await client.post(
            f"/api/v1/contradictions/{gst_contradiction_id}/review",
            json={
                "review_note": "Confirmed typo in financial statement header; corrected GSTIN attached",
                "resolution_status": "RESOLVED",
                "reevaluation_requested": True,
            },
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_rev.status_code == 200
        assert res_rev.json()["resolution_status"] == "RESOLVED"

        # Cross-user 403 checks
        assert (
            await client.get(
                f"/api/v1/analyses/{analysis_id}/similar-work/projects",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/analyses/{analysis_id}/knockout/readiness",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403
        assert (
            await client.get(
                f"/api/v1/analyses/{analysis_id}/contradictions",
                headers={"Authorization": f"Bearer {token_b}"},
            )
        ).status_code == 403

