"""Idempotent startup bootstrap for serverless/ephemeral environments (e.g. Vercel)."""

from __future__ import annotations

import asyncio
import hashlib
import uuid
from pathlib import Path

import fitz
from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import hash_password
from app.database.init_db import init_db
from app.database.session import get_session_factory
from app.models.analysis import Analysis, AnalysisStatus
from app.models.audit_event import AuditEvent
from app.models.business_profile import BusinessProfile
from app.models.compliance_decision import ComplianceDecision
from app.models.corrigendum import Corrigendum
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.evidence_match import EvidenceRequirementMatch
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.models.user import User
from app.schemas.clausedrift import ClauseInput
from app.schemas.similar_work import ProjectInput
from app.services.clausedrift_service import compare_tender_versions, create_tender_version
from app.services.contradiction_service import detect_contradictions
from app.services.knockout_service import run_knockout_screening
from app.services.prebid_service import generate_prebid_queries
from app.services.proofgraph_service import build_or_refresh_proofgraph
from app.services.reliability_service import run_reliability_validation
from app.services.report_service import generate_report
from app.services.similar_work_service import evaluate_experience, extract_experience_projects

_bootstrap_lock = asyncio.Lock()
_bootstrapped = False

# Deterministic IDs so every serverless container resolves the exact same demo user & analysis
DEMO_USER_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-user")
DEMO_PROFILE_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-profile")
DEMO_ANALYSIS_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-analysis-0142")
DEMO_DOC_TENDER_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-doc-tender")
DEMO_DOC_CORR_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-doc-corr")
DEMO_DOC_FIN_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-doc-fin")
DEMO_DOC_GST_ID = uuid.uuid5(uuid.NAMESPACE_DNS, "bidrakshak-demo-doc-gst")


def _create_pdf_and_render(
    storage_root: Path,
    user_id: uuid.UUID,
    analysis_id: uuid.UUID,
    doc_id: uuid.UUID,
    filename: str,
    pages_lines: list[list[str]],
) -> tuple[str, str, int, list[tuple[int, str, int, int, str]]]:
    rel_pdf = Path("uploads") / str(user_id) / str(analysis_id) / f"{doc_id}_{filename}"
    abs_pdf = storage_root / rel_pdf
    abs_pdf.parent.mkdir(parents=True, exist_ok=True)

    doc = fitz.open()
    for lines in pages_lines:
        p = doc.new_page(width=595, height=842)
        y = 60
        for ln in lines:
            p.insert_text((50, y), ln, fontsize=11)
            y += 20
    pdf_bytes = doc.tobytes()
    abs_pdf.write_bytes(pdf_bytes)
    sha256 = hashlib.sha256(pdf_bytes).hexdigest()

    rendered_pages: list[tuple[int, str, int, int, str]] = []
    img_dir = storage_root / "page_images" / str(user_id) / str(analysis_id) / str(doc_id)
    img_dir.mkdir(parents=True, exist_ok=True)
    for idx in range(len(doc)):
        page = doc[idx]
        pix = page.get_pixmap(dpi=120)
        rel_img = Path("page_images") / str(user_id) / str(analysis_id) / str(doc_id) / f"page_{idx + 1}.png"
        (storage_root / rel_img).write_bytes(pix.tobytes("png"))
        rendered_pages.append((idx + 1, str(rel_img), pix.width, pix.height, page.get_text("text")))

    page_count = len(doc)
    doc.close()
    return str(rel_pdf), sha256, page_count, rendered_pages


async def ensure_serverless_bootstrapped() -> None:
    """Create tables and seed demo@bidrakshak.in once per serverless container."""
    global _bootstrapped
    if _bootstrapped:
        return

    async with _bootstrap_lock:
        if _bootstrapped:
            return
        try:
            settings = get_settings()
            storage_root = Path(settings.storage_path)
            storage_root.mkdir(parents=True, exist_ok=True)
            await init_db()

            session_factory = get_session_factory()
            async with session_factory() as db:
                user = (
                    await db.execute(select(User).where(User.email == "demo@bidrakshak.in"))
                ).scalar_one_or_none()
                if user is None:
                    user = User(
                        id=DEMO_USER_ID,
                        email="demo@bidrakshak.in",
                        hashed_password=hash_password("BidRakshak@2026"),
                        full_name="Aarohan Engineering Pvt. Ltd.",
                        is_active=True,
                    )
                    db.add(user)
                    await db.flush()

                profile = (
                    await db.execute(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
                ).scalar_one_or_none()
                if profile is None:
                    profile = BusinessProfile(
                        id=DEMO_PROFILE_ID,
                        user_id=user.id,
                        business_name="Aarohan Engineering Pvt. Ltd.",
                        registration_number="U31900MH2018PTC309412",
                        business_address="Plot B-42, MIDC Bhosari, Pune, Maharashtra 411026",
                        contact_details="procurement@aarohan-demo.in",
                        business_category="Renewable Energy & Electrical EPC",
                        udyam_registration_number="UDYAM-MH-26-0048192",
                        msme_category="Small Enterprise",
                    )
                    db.add(profile)
                    await db.flush()

                existing = (
                    await db.execute(
                        select(Analysis).where(
                            Analysis.user_id == user.id,
                            Analysis.tender_reference == "BR-DEMO-2026-0142",
                        )
                    )
                ).scalar_one_or_none()

                if existing is None:
                    analysis = Analysis(
                        id=DEMO_ANALYSIS_ID,
                        user_id=user.id,
                        business_profile_id=profile.id,
                        name="Supply and Installation of Solar Street Lighting Systems (Synthetic Demo)",
                        tender_reference="BR-DEMO-2026-0142",
                        procuring_department="Maharashtra Energy Development Agency (Synthetic)",
                        notes="Seeded synthetic demonstration tender covering ClauseDrift, ProofGraph, Similar-Work, Contradictions, Knockout, Pre-Bid Queries, and PDF Reporting.",
                        status=AnalysisStatus.COMPLETED,
                        model_state="SYNTHETIC_FIXTURE_MODE",
                        is_synthetic_fixture=True,
                    )
                    db.add(analysis)
                    await db.flush()

                    rel_t, sha_t, cnt_t, pages_t = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        DEMO_DOC_TENDER_ID,
                        "Tender_Solar_Street_Lighting_2026.pdf",
                        [
                            [
                                "SYNTHETIC TENDER DOCUMENT - BR-DEMO-2026-0142",
                                "Title: Supply and Installation of Solar Street Lighting Systems",
                                "Clause 3.1: Bidder must hold a valid GST Registration Certificate.",
                                "Clause 4.2: Minimum average annual turnover of INR 2.00 Crore over last 3 FYs.",
                            ],
                            [
                                "Clause 5.1: Earnest Money Deposit (EMD) of INR 2,00,000 is mandatory.",
                                "Clause 6.1: Bidder must have 3 completed similar solar street lighting projects worth INR 50 Lakh each.",
                            ],
                        ],
                    )
                    doc_tender = Document(
                        id=DEMO_DOC_TENDER_ID,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.TENDER,
                        original_filename="Tender_Solar_Street_Lighting_2026.pdf",
                        storage_path=rel_t,
                        mime_type="application/pdf",
                        file_size_bytes=4096,
                        sha256=sha_t,
                        page_count=cnt_t,
                        processing_status="COMPLETED",
                    )

                    rel_c, sha_c, cnt_c, pages_c = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        DEMO_DOC_CORR_ID,
                        "Corrigendum_1_Solar_2026.pdf",
                        [
                            [
                                "CORRIGENDUM NO. 1 (SYNTHETIC) - BR-DEMO-2026-0142",
                                "Clause 4.2 Amended: Minimum average annual turnover revised to INR 3.00 Crore over last 3 FYs.",
                                "Clause 3.1 Unchanged: Bidder must hold a valid GST Registration Certificate.",
                            ]
                        ],
                    )
                    doc_corr = Document(
                        id=DEMO_DOC_CORR_ID,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.CORRIGENDUM,
                        original_filename="Corrigendum_1_Solar_2026.pdf",
                        storage_path=rel_c,
                        mime_type="application/pdf",
                        file_size_bytes=2048,
                        sha256=sha_c,
                        page_count=cnt_c,
                        processing_status="COMPLETED",
                    )

                    rel_f, sha_f, cnt_f, pages_f = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        DEMO_DOC_FIN_ID,
                        "CA_Turnover_Certificate_Aarohan.pdf",
                        [
                            [
                                "CA TURNOVER CERTIFICATE (SYNTHETIC)",
                                "Entity: Aarohan Engineering Pvt. Ltd.",
                                "GSTIN: 27AABCA1234F1Z5",
                                "Average Annual Turnover (FY 2023-26): INR 2.40 Crore",
                            ]
                        ],
                    )
                    doc_fin = Document(
                        id=DEMO_DOC_FIN_ID,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.FINANCIAL_STATEMENT,
                        original_filename="CA_Turnover_Certificate_Aarohan.pdf",
                        storage_path=rel_f,
                        mime_type="application/pdf",
                        file_size_bytes=2048,
                        sha256=sha_f,
                        page_count=cnt_f,
                        processing_status="COMPLETED",
                    )

                    rel_g, sha_g, cnt_g, pages_g = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        DEMO_DOC_GST_ID,
                        "GST_Certificate_Aarohan.pdf",
                        [
                            [
                                "GST REGISTRATION CERTIFICATE (SYNTHETIC)",
                                "Legal Name: Aarohan Engineering Private Limited",
                                "GSTIN: 27AABCA9999K1Z2",
                                "Status: Active",
                            ]
                        ],
                    )
                    doc_gst = Document(
                        id=DEMO_DOC_GST_ID,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.GST_CERTIFICATE,
                        original_filename="GST_Certificate_Aarohan.pdf",
                        storage_path=rel_g,
                        mime_type="application/pdf",
                        file_size_bytes=2048,
                        sha256=sha_g,
                        page_count=cnt_g,
                        processing_status="COMPLETED",
                    )

                    db.add_all([doc_tender, doc_corr, doc_fin, doc_gst])
                    await db.flush()

                    for doc_obj, p_list in [
                        (doc_tender, pages_t),
                        (doc_corr, pages_c),
                        (doc_fin, pages_f),
                        (doc_gst, pages_g),
                    ]:
                        for pno, img_rel, w, h, txt in p_list:
                            db.add(
                                DocumentPage(
                                    document_id=doc_obj.id,
                                    page_number=pno,
                                    image_path=img_rel,
                                    width_px=w,
                                    height_px=h,
                                    text_layer=txt,
                                    is_readable=True,
                                )
                            )

                    db.add(
                        Corrigendum(
                            analysis_id=analysis.id,
                            document_id=doc_corr.id,
                            corrigendum_number=1,
                            issued_date_raw="2026-12-20",
                            precedence_instruction="Corrigendum 1 supersedes Clause 4.2 of original tender.",
                        )
                    )

                    req_gst = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        category="MANDATORY_DOCUMENTS",
                        requirement_key="DOC.gst",
                        requirement_name="GST Registration Certificate",
                        extracted_value="Valid GST Certificate",
                        source_page=1,
                        source_text="Clause 3.1: Bidder must hold a valid GST Registration Certificate.",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    req_turn = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        category="FINANCIAL_ELIGIBILITY",
                        requirement_key="FINANCIAL.turnover",
                        requirement_name="Minimum Annual Turnover",
                        extracted_value="INR 2.00 Crore",
                        source_page=1,
                        source_text="Clause 4.2: Minimum average annual turnover of INR 2.00 Crore over last 3 FYs.",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    req_emd = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        category="EMD_AND_SECURITY",
                        requirement_key="EMD.amount",
                        requirement_name="Earnest Money Deposit (EMD)",
                        extracted_value="INR 2,00,000",
                        source_page=2,
                        source_text="Clause 5.1: Earnest Money Deposit (EMD) of INR 2,00,000 is mandatory. Bids without EMD receipt or valid exemption proof shall be rejected.",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    req_exp = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        category="EXPERIENCE",
                        requirement_key="EXP.similar_work",
                        requirement_name="Similar-Work Experience",
                        extracted_value="3 completed solar street lighting projects worth INR 50 Lakh each",
                        source_page=2,
                        source_text="Clause 6.1: Bidder must have 3 completed similar solar street lighting projects worth INR 50 Lakh each.",
                        extraction_status="AMBIGUOUS",
                        evidence_type="EXPLICIT",
                        review_flag=True,
                    )
                    db.add_all([req_gst, req_turn, req_emd, req_exp])
                    await db.flush()

                    ev_gst = SupportingEvidence(
                        analysis_id=analysis.id,
                        requirement_id=req_gst.id,
                        document_id=doc_gst.id,
                        page_number=1,
                        extracted_text="GSTIN: 27AABCA9999K1Z2, Legal Name: Aarohan Engineering Private Limited, Active",
                        doc_category="GST_CERTIFICATE",
                        extracted_fields={
                            "business_name": "Aarohan Engineering Private Limited",
                            "gstin": "27AABCA9999K1Z2",
                        },
                        extraction_status="EXTRACTED",
                        validation_status="VALID",
                        is_synthetic_fixture=True,
                    )
                    ev_fin = SupportingEvidence(
                        analysis_id=analysis.id,
                        requirement_id=req_turn.id,
                        document_id=doc_fin.id,
                        page_number=1,
                        extracted_text="Average Annual Turnover (FY 2023-26): INR 2.40 Crore",
                        doc_category="FINANCIAL_STATEMENT",
                        extracted_fields={
                            "business_name": "Aarohan Engineering Pvt. Ltd.",
                            "gstin": "27AABCA1234F1Z5",
                            "annual_turnover": "INR 2.40 Crore",
                        },
                        extraction_status="EXTRACTED",
                        validation_status="VALID",
                        is_synthetic_fixture=True,
                    )
                    db.add_all([ev_gst, ev_fin])
                    await db.flush()

                    db.add_all(
                        [
                            EvidenceRequirementMatch(
                                analysis_id=analysis.id,
                                requirement_id=req_gst.id,
                                supporting_evidence_id=ev_gst.id,
                                match_reason="GST Registration Certificate matches mandatory registration requirement.",
                                is_relevant=True,
                            ),
                            EvidenceRequirementMatch(
                                analysis_id=analysis.id,
                                requirement_id=req_turn.id,
                                supporting_evidence_id=ev_fin.id,
                                match_reason="CA certificate shows INR 2.40 Crore against original INR 2.00 Crore threshold.",
                                is_relevant=True,
                            ),
                        ]
                    )

                    db.add_all(
                        [
                            ComplianceDecision(
                                analysis_id=analysis.id,
                                requirement_id=req_gst.id,
                                supporting_evidence_id=ev_gst.id,
                                decision="ACCEPT",
                                verification_result="MANDATORY_DOC_VERIFIED",
                                reason="Active synthetic GST registration verified on p.1.",
                                recommended_action=None,
                                is_synthetic_fixture=True,
                                is_current=True,
                            ),
                            ComplianceDecision(
                                analysis_id=analysis.id,
                                requirement_id=req_turn.id,
                                supporting_evidence_id=ev_fin.id,
                                decision="ACCEPT",
                                verification_result="FINANCIAL_ELIGIBILITY_PASSED",
                                reason="INR 2.40 Crore satisfies original INR 2.00 Crore threshold.",
                                recommended_action="Re-verify against Corrigendum 1 revised threshold (INR 3.00 Crore).",
                                is_synthetic_fixture=True,
                                is_current=True,
                            ),
                            ComplianceDecision(
                                analysis_id=analysis.id,
                                requirement_id=req_emd.id,
                                supporting_evidence_id=None,
                                decision="ABSTAIN",
                                verification_result="MISSING_EVIDENCE",
                                reason="No EMD payment receipt or valid exemption certificate uploaded.",
                                recommended_action="Upload INR 2,00,000 EMD payment receipt or tender-compliant exemption proof.",
                                is_synthetic_fixture=True,
                                is_current=True,
                            ),
                            ComplianceDecision(
                                analysis_id=analysis.id,
                                requirement_id=req_exp.id,
                                supporting_evidence_id=None,
                                decision="SEND_FOR_REVIEW",
                                verification_result="NEEDS_CLARIFICATION",
                                reason="Aggregation rules for 3 similar projects require human verification.",
                                recommended_action="Upload 3rd project completion certificate or raise pre-bid query.",
                                is_synthetic_fixture=True,
                                is_current=True,
                            ),
                        ]
                    )
                    db.add(
                        AuditEvent(
                            user_id=user.id,
                            analysis_id=analysis.id,
                            event_type="DEMO_ANALYSIS_SEEDED",
                            details={"tender_reference": "BR-DEMO-2026-0142"},
                        )
                    )
                    await db.flush()

                    v1 = await create_tender_version(
                        db,
                        analysis_id=analysis.id,
                        user_id=user.id,
                        document_id=doc_tender.id,
                        version_identifier="v1.0",
                        version_type="ORIGINAL_TENDER",
                        clauses_override=[
                            ClauseInput(
                                clause_number="3.1",
                                clause_heading="GST Registration",
                                original_text="Clause 3.1: Bidder must hold a valid GST Registration Certificate.",
                                source_page=1,
                            ),
                            ClauseInput(
                                clause_number="4.2",
                                clause_heading="Minimum Annual Turnover",
                                original_text="Clause 4.2: Minimum average annual turnover of INR 2.00 Crore over last 3 FYs.",
                                source_page=1,
                            ),
                        ],
                    )
                    v2 = await create_tender_version(
                        db,
                        analysis_id=analysis.id,
                        user_id=user.id,
                        document_id=doc_corr.id,
                        version_identifier="v1.1-CORR1",
                        version_type="CORRIGENDUM",
                        previous_version_id=v1.id,
                        supersession_note="Corrigendum 1 supersedes Clause 4.2 turnover threshold.",
                        clauses_override=[
                            ClauseInput(
                                clause_number="3.1",
                                clause_heading="GST Registration",
                                original_text="Clause 3.1: Bidder must hold a valid GST Registration Certificate.",
                                source_page=1,
                            ),
                            ClauseInput(
                                clause_number="4.2",
                                clause_heading="Minimum Annual Turnover",
                                original_text="Clause 4.2: Minimum average annual turnover of INR 3.00 Crore over last 3 FYs.",
                                source_page=1,
                            ),
                        ],
                    )
                    await compare_tender_versions(
                        db,
                        analysis_id=analysis.id,
                        user_id=user.id,
                        base_version_id=v1.id,
                        target_version_id=v2.id,
                    )
                    await extract_experience_projects(
                        db,
                        analysis_id=analysis.id,
                        user_id=user.id,
                        projects_override=[
                            ProjectInput(
                                document_id=doc_fin.id,
                                page_number=1,
                                project_name="Pune Smart Solar Streetlight Phase I",
                                client_name="Pune Municipal Corp",
                                client_category="Government",
                                work_order_number="WO-2025-11",
                                project_description="Solar street lighting systems supply and installation",
                                completion_date_raw="2025-09-15",
                                contract_value_raw="INR 62 Lakh",
                                contract_value_inr=6200000,
                                completion_status="COMPLETED",
                                work_order_ref="WO-2025-11",
                                completion_cert_ref="CC-2025-11",
                            ),
                            ProjectInput(
                                document_id=doc_fin.id,
                                page_number=1,
                                project_name="Nashik Highway Solar Lighting",
                                client_name="MSRDC",
                                client_category="Government",
                                work_order_number="WO-2024-88",
                                project_description="Solar street lighting systems installation",
                                completion_date_raw="2024-11-20",
                                contract_value_raw="INR 54 Lakh",
                                contract_value_inr=5400000,
                                completion_status="COMPLETED",
                                work_order_ref="WO-2024-88",
                                completion_cert_ref="CC-2024-88",
                            ),
                            ProjectInput(
                                document_id=doc_fin.id,
                                page_number=1,
                                project_name="Nagpur Industrial Park Lighting",
                                client_name="MIDC",
                                client_category="Government",
                                work_order_number="WO-2026-03",
                                project_description="Solar street lighting systems",
                                completion_date_raw=None,
                                contract_value_raw="INR 58 Lakh",
                                contract_value_inr=5800000,
                                completion_status="ONGOING",
                                work_order_ref="WO-2026-03",
                                completion_cert_ref=None,
                            ),
                        ],
                    )
                    await evaluate_experience(db, analysis_id=analysis.id, user_id=user.id)
                    await detect_contradictions(db, analysis_id=analysis.id, user_id=user.id)
                    await run_reliability_validation(db, analysis_id=analysis.id, user_id=user.id)
                    await run_knockout_screening(db, analysis_id=analysis.id, user_id=user.id)
                    await build_or_refresh_proofgraph(db, analysis_id=analysis.id, user_id=user.id)
                    await generate_prebid_queries(db, analysis_id=analysis.id, user_id=user.id)
                    await generate_report(db, analysis_id=analysis.id, user_id=user.id, report_format="PDF")
                await db.commit()
            _bootstrapped = True
            logger.info("Serverless database & demo seed bootstrapped.")
        except Exception as exc:
            logger.warning("Serverless bootstrap warning: %s", exc)
