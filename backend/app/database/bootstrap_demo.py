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
from app.models.business_profile import BusinessProfile
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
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
                        user_id=user.id,
                        business_profile_id=profile.id,
                        name="Supply and Installation of Solar Street Lighting Systems (Synthetic Demo)",
                        tender_reference="BR-DEMO-2026-0142",
                        procuring_department="Maharashtra Energy Development Agency (Synthetic)",
                        notes="Auto-seeded synthetic demonstration tender for Track 3: Zero Silent Errors.",
                        status=AnalysisStatus.COMPLETED,
                        model_state="SYNTHETIC_FIXTURE_MODE",
                        is_synthetic_fixture=True,
                    )
                    db.add(analysis)
                    await db.flush()

                    doc_tender_id = uuid.uuid4()
                    rel_t, sha_t, cnt_t, pages_t = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        doc_tender_id,
                        "Tender_Solar_Street_Lighting_2026.pdf",
                        [
                            [
                                "SYNTHETIC TENDER DOCUMENT - BR-DEMO-2026-0142",
                                "Title: Supply and Installation of Solar Street Lighting Systems",
                                "Submission Deadline: 2026-12-30 17:00 IST",
                                "Clause 3.1: Minimum Average Annual Turnover of INR 1.50 Crore.",
                                "Clause 3.2: EMD of INR 2,50,000 (Exempted for valid Udyam MSME).",
                            ],
                            [
                                "Clause 3.3: Minimum 2 completed similar solar street lighting works >= INR 50 Lakh.",
                                "Clause 3.4: Valid ISO 9001:2015 and GST Registration mandatory.",
                            ],
                        ],
                    )
                    doc_tender = Document(
                        id=doc_tender_id,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.TENDER,
                        original_filename="Tender_Solar_Street_Lighting_2026.pdf",
                        storage_path=rel_t,
                        mime_type="application/pdf",
                        file_size_bytes=2048,
                        sha256=sha_t,
                        page_count=cnt_t,
                        processing_status="COMPLETED",
                    )
                    db.add(doc_tender)
                    for pno, img_p, w, h, txt in pages_t:
                        db.add(
                            DocumentPage(
                                document_id=doc_tender.id,
                                page_number=pno,
                                image_path=img_p,
                                width_px=w,
                                height_px=h,
                                text_layer=txt,
                                is_readable=True,
                            )
                        )

                    doc_fin_id = uuid.uuid4()
                    rel_f, sha_f, cnt_f, pages_f = _create_pdf_and_render(
                        storage_root,
                        user.id,
                        analysis.id,
                        doc_fin_id,
                        "Bidder_Financials_Experience_Certs.pdf",
                        [
                            [
                                "CA TURNOVER & EXPERIENCE CERTIFICATE",
                                "Bidder: Aarohan Engineering Pvt. Ltd.",
                                "Average Annual Turnover (FY23-25): INR 2.45 Crore",
                                "Udyam Registration: UDYAM-MH-26-0048192 | GSTIN: 27AABCA1234D1Z5",
                                "Completed Work 1: Pune Smart Solar Streetlight - INR 62 Lakh (2025-09-15)",
                                "Completed Work 2: Nashik Highway Solar Lighting - INR 54 Lakh (2024-11-20)",
                            ]
                        ],
                    )
                    doc_fin = Document(
                        id=doc_fin_id,
                        analysis_id=analysis.id,
                        doc_role=DocumentRole.FINANCIAL_STATEMENT,
                        original_filename="Bidder_Financials_Experience_Certs.pdf",
                        storage_path=rel_f,
                        mime_type="application/pdf",
                        file_size_bytes=1536,
                        sha256=sha_f,
                        page_count=cnt_f,
                        processing_status="COMPLETED",
                    )
                    db.add(doc_fin)
                    for pno, img_p, w, h, txt in pages_f:
                        db.add(
                            DocumentPage(
                                document_id=doc_fin.id,
                                page_number=pno,
                                image_path=img_p,
                                width_px=w,
                                height_px=h,
                                text_layer=txt,
                                is_readable=True,
                            )
                        )
                    await db.flush()

                    req_to = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        source_page=1,
                        category="FINANCIAL_ELIGIBILITY",
                        requirement_key="FINANCIAL.turnover",
                        requirement_name="Minimum Average Annual Turnover",
                        extracted_value="INR 1.50 Crore",
                        source_text="Clause 3.1: Minimum Average Annual Turnover of INR 1.50 Crore.",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    req_emd = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        source_page=1,
                        category="EMD_AND_SECURITY",
                        requirement_key="EMD.amount",
                        requirement_name="EMD Payment or Valid Udyam MSME Exemption",
                        extracted_value="INR 2,50,000 (Exempted for valid Udyam MSME)",
                        source_text="Clause 3.2: EMD of INR 2,50,000 (Exempted for valid Udyam MSME).",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    req_iso = TenderRequirement(
                        analysis_id=analysis.id,
                        source_document_id=doc_tender.id,
                        source_page=2,
                        category="MANDATORY_DOCUMENTS",
                        requirement_key="DOC.iso_9001",
                        requirement_name="Valid ISO 9001:2015 Certificate",
                        extracted_value="Valid ISO 9001:2015 mandatory",
                        source_text="Clause 3.4: Valid ISO 9001:2015 and GST Registration mandatory.",
                        extraction_status="EXTRACTED",
                        evidence_type="EXPLICIT",
                    )
                    db.add_all([req_to, req_emd, req_iso])
                    await db.flush()

                    db.add_all(
                        [
                            SupportingEvidence(
                                analysis_id=analysis.id,
                                requirement_id=req_to.id,
                                document_id=doc_fin.id,
                                page_number=1,
                                doc_category="FINANCIAL_STATEMENT",
                                extracted_text="Average Annual Turnover (FY23-25): INR 2.45 Crore",
                                extracted_fields={
                                    "business_name": "Aarohan Engineering Pvt. Ltd.",
                                    "annual_turnover": "INR 2.45 Crore",
                                },
                                extraction_status="EXTRACTED",
                                validation_status="VALID",
                                is_synthetic_fixture=True,
                            ),
                            SupportingEvidence(
                                analysis_id=analysis.id,
                                requirement_id=req_emd.id,
                                document_id=doc_fin.id,
                                page_number=1,
                                doc_category="SUPPORTING",
                                extracted_text="Udyam Registration: UDYAM-MH-26-0048192",
                                extracted_fields={
                                    "udyam_registration": "UDYAM-MH-26-0048192",
                                },
                                extraction_status="EXTRACTED",
                                validation_status="VALID",
                                is_synthetic_fixture=True,
                            ),
                        ]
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
                                clause_heading="Minimum Annual Turnover",
                                original_text="Minimum Average Annual Turnover of INR 1.50 Crore.",
                                source_page=1,
                            )
                        ],
                    )
                    v2 = await create_tender_version(
                        db,
                        analysis_id=analysis.id,
                        user_id=user.id,
                        document_id=doc_tender.id,
                        version_identifier="v1.1-CORR1",
                        version_type="CORRIGENDUM",
                        previous_version_id=v1.id,
                        supersession_note="Corrigendum 1 updates Clause 3.1 turnover threshold.",
                        clauses_override=[
                            ClauseInput(
                                clause_number="3.1",
                                clause_heading="Minimum Annual Turnover",
                                original_text="Minimum Average Annual Turnover of INR 1.75 Crore.",
                                source_page=1,
                            )
                        ],
                    )
                    await compare_tender_versions(
                        db, analysis_id=analysis.id, user_id=user.id, base_version_id=v1.id, target_version_id=v2.id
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

