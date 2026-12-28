"""7-category Tender Requirement Extraction & Reliability Validation Service."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import logger
from app.database.session import get_session_factory
from app.models.analysis import Analysis, AnalysisStatus
from app.models.audit_event import AuditEvent
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.inference_output import RawInferenceOutput
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.tender_requirement import TenderRequirement
from app.services.patram_service import infer_page_with_patram
from extraction.normalizers import normalize_indian_currency, normalize_tender_date

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)

CATEGORIES: dict[str, list[str]] = {
    "TENDER_INFO": [
        "tender_title",
        "tender_reference",
        "issuing_authority",
        "department",
        "tender_category",
        "submission_deadline",
        "bid_opening_info",
        "tender_validity_period",
        "contact_info",
    ],
    "FINANCIAL_ELIGIBILITY": [
        "minimum_annual_turnover",
        "financial_years",
        "average_turnover_conditions",
        "net_worth_requirements",
        "audited_financial_statements",
        "ca_certificate_requirement",
    ],
    "EMD_SECURITY": [
        "emd_amount",
        "emd_payment_method",
        "emd_exemption_conditions",
        "exemption_documentation",
        "performance_security",
        "security_deposit",
    ],
    "EXPERIENCE_ELIGIBILITY": [
        "min_similar_projects",
        "min_project_value",
        "estimated_value_percentage",
        "experience_period",
        "govt_or_private_condition",
        "completion_certificate_req",
        "work_order_req",
        "similar_work_definition",
    ],
    "MANDATORY_DOCUMENTS": [
        "company_registration",
        "gst_certificate",
        "pan_documentation",
        "udyam_certificate",
        "declarations_and_undertakings",
    ],
    "TECHNICAL_OPERATIONAL": [
        "technical_specifications",
        "delivery_conditions",
        "installation_req",
        "quality_standards",
    ],
    "LEGAL_ADMINISTRATIVE": [
        "eligibility_conditions",
        "disqualification_conditions",
        "blacklisting_declaration",
        "integrity_pact",
        "bid_submission_instructions",
    ],
}

_CURRENCY_KEYS = {
    "minimum_annual_turnover",
    "net_worth_requirements",
    "emd_amount",
    "performance_security",
    "security_deposit",
    "min_project_value",
}
_DATE_KEYS = {"submission_deadline", "bid_opening_info"}


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    m = _JSON_BLOCK_RE.search(cleaned)
    if m:
        cleaned = m.group(1)
    else:
        s, e = cleaned.find("{"), cleaned.rfind("}")
        if s != -1 and e != -1 and e > s:
            cleaned = cleaned[s : end_idx(cleaned, e)]
    obj = json.loads(cleaned)
    if not isinstance(obj, dict):
        raise ValueError("Model JSON output must be a JSON object.")
    return obj


def end_idx(s: str, e: int) -> int:
    return e + 1


def _normalize_value(key: str, val: str | None) -> dict[str, Any] | None:
    if not val:
        return None
    if key in _CURRENCY_KEYS:
        return normalize_indian_currency(val).model_dump()
    if key in _DATE_KEYS:
        return normalize_tender_date(val).model_dump()
    return None


async def run_extraction_job(
    *,
    job_id: uuid.UUID,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
    use_synthetic_fixture: bool = False,
    retry_failed_only: bool = False,
    session_factory=None,
) -> None:
    """Run Patram 1.5 across all rendered pages of tender documents in an analysis."""
    factory = session_factory or get_session_factory()
    settings = get_settings()

    async with factory() as db:
        job = (await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))).scalar_one_or_none()
        analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one_or_none()
        if job is None or analysis is None:
            return

        job.status = JobStatus.PROCESSING_PAGES
        job.started_at = datetime.now(timezone.utc)
        job.current_step = "Running Patram 1.5 extraction"
        job.progress_pct = 0.1
        analysis.status = AnalysisStatus.PROCESSING
        analysis.is_synthetic_fixture = use_synthetic_fixture
        analysis.model_state = "SYNTHETIC_FIXTURE_MODE" if use_synthetic_fixture else "PATRAM_LOADING"
        await db.commit()

        docs = (
            await db.execute(
                select(Document)
                .where(Document.analysis_id == analysis_id, Document.doc_role == DocumentRole.TENDER)
                .order_by(Document.created_at.asc())
            )
        ).scalars().all()

        if not docs:
            job.status = JobStatus.FAILED
            job.error_message = "No TENDER documents found for this analysis."
            job.finished_at = datetime.now(timezone.utc)
            analysis.status = AnalysisStatus.FAILED
            await db.commit()
            return

        pages_to_process: list[tuple[Document, DocumentPage]] = []
        for doc in docs:
            pages = (
                await db.execute(
                    select(DocumentPage)
                    .where(DocumentPage.document_id == doc.id)
                    .order_by(DocumentPage.page_number.asc())
                )
            ).scalars().all()
            for pg in pages:
                if retry_failed_only:
                    last_raw = (
                        await db.execute(
                            select(RawInferenceOutput)
                            .where(RawInferenceOutput.document_page_id == pg.id)
                            .order_by(RawInferenceOutput.created_at.desc())
                        )
                    ).scalars().first()
                    if last_raw is not None and last_raw.status == "success":
                        continue
                pages_to_process.append((doc, pg))

        total = len(pages_to_process)
        succeeded_pages = 0
        failed_pages = 0
        parsed_by_key: dict[str, list[dict[str, Any]]] = {}

        for idx, (doc, pg) in enumerate(pages_to_process, start=1):
            job.progress_pct = round(0.1 + 0.75 * (idx / max(1, total)), 2)
            job.current_step = f"Reading {doc.original_filename} page {pg.page_number} ({idx}/{total})"
            await db.commit()

            if not pg.is_readable:
                failed_pages += 1
                db.add(
                    RawInferenceOutput(
                        document_page_id=pg.id,
                        job_id=job.id,
                        attempt_index=1,
                        model_id="SKIPPED_UNREADABLE_PAGE",
                        backend="opencv_quality_gate",
                        is_synthetic_fixture=use_synthetic_fixture,
                        prompt_text="Skipped unreadable page",
                        raw_output=None,
                        status="failed",
                        error_type="UnreadablePageError",
                        error_message=f"Page flagged unreadable: {pg.quality_warnings}",
                        latency_ms=0.0,
                    )
                )
                await db.commit()
                continue

            abs_img = settings.storage_path / pg.image_path
            rec, _ = await infer_page_with_patram(
                image_path=abs_img,
                document_name=doc.original_filename,
                page_number=pg.page_number,
                use_synthetic_fixture=use_synthetic_fixture,
                text_layer=pg.text_layer,
            )

            raw_row = RawInferenceOutput(
                document_page_id=pg.id,
                job_id=job.id,
                attempt_index=1,
                model_id=rec.model_id,
                revision=rec.revision,
                backend=rec.backend,
                is_synthetic_fixture=use_synthetic_fixture,
                config_snapshot=rec.config_snapshot,
                prompt_text=rec.prompt,
                raw_output=rec.raw_output,
                status=rec.status,
                error_type=rec.error_type,
                error_message=rec.error_message,
                latency_ms=round(rec.runtime_seconds * 1000.0, 2),
            )
            db.add(raw_row)
            await db.flush()
            await db.refresh(raw_row)

            if rec.status != "success" or not rec.raw_output:
                failed_pages += 1
                await db.commit()
                continue

            try:
                payload = _parse_json_object(rec.raw_output)
                succeeded_pages += 1
                for cat, keys in CATEGORIES.items():
                    cat_obj = payload.get(cat, {})
                    if not isinstance(cat_obj, dict):
                        continue
                    for key in keys:
                        entry = cat_obj.get(key)
                        if not isinstance(entry, dict):
                            continue
                        val = entry.get("value")
                        src_text = entry.get("source_text")
                        ext_status = entry.get("extraction_status", "NOT_FOUND")
                        ev_type = entry.get("evidence_type", "EXPLICIT")
                        if val is None or ext_status == "NOT_FOUND":
                            continue
                        parsed_by_key.setdefault(f"{cat}.{key}", []).append(
                            {
                                "category": cat,
                                "key": key,
                                "value": str(val),
                                "source_text": str(src_text) if src_text else None,
                                "extraction_status": ext_status,
                                "evidence_type": ev_type,
                                "doc_id": doc.id,
                                "page_number": pg.page_number,
                                "raw_id": raw_row.id,
                                "model_id": rec.model_id,
                            }
                        )
            except Exception as exc:
                failed_pages += 1
                raw_row.status = "malformed_output"
                raw_row.error_type = type(exc).__name__
                raw_row.error_message = f"JSON parse error: {exc}"

            await db.commit()

        # Replace non-reviewed requirements when doing a fresh full extraction
        if not retry_failed_only:
            await db.execute(delete(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
            await db.commit()

        for cat, keys in CATEGORIES.items():
            for key in keys:
                full_key = f"{cat}.{key}"
                req_name = key.replace("_", " ").title()
                candidates = parsed_by_key.get(full_key, [])

                if not candidates:
                    if not retry_failed_only:
                        db.add(
                            TenderRequirement(
                                analysis_id=analysis_id,
                                requirement_key=full_key,
                                category=cat,
                                requirement_name=req_name,
                                extraction_status="NOT_FOUND",
                                validation_status="NOT_FOUND",
                            )
                        )
                    continue

                distinct_vals = {" ".join(c["value"].lower().split()) for c in candidates}
                first = candidates[0]
                if len(distinct_vals) > 1:
                    status_val = "AMBIGUOUS"
                    val_status = "CONFLICTING_PAGES"
                    review_flag = True
                    ext_val = " | ".join(f"{c['value']} (p.{c['page_number']})" for c in candidates)
                elif not (first["source_text"] or "").strip():
                    status_val = "NEEDS_REVIEW"
                    val_status = "UNSUPPORTED_SOURCE_TEXT"
                    review_flag = True
                    ext_val = first["value"]
                elif first["evidence_type"] == "INFERRED" or first["extraction_status"] == "AMBIGUOUS":
                    status_val = "NEEDS_REVIEW"
                    val_status = "REQUIRES_VERIFICATION"
                    review_flag = True
                    ext_val = first["value"]
                else:
                    status_val = "EXTRACTED"
                    val_status = "SCHEMA_VALIDATED"
                    review_flag = False
                    ext_val = first["value"]

                db.add(
                    TenderRequirement(
                        analysis_id=analysis_id,
                        requirement_key=full_key,
                        category=cat,
                        requirement_name=req_name,
                        extracted_value=ext_val,
                        normalized_value=_normalize_value(key, first["value"]),
                        source_document_id=first["doc_id"],
                        raw_inference_id=first["raw_id"],
                        source_page=first["page_number"],
                        source_text=first["source_text"],
                        extraction_status=status_val,
                        evidence_type=first["evidence_type"],
                        model_version=first["model_id"],
                        validation_status=val_status,
                        review_flag=review_flag,
                    )
                )

        if succeeded_pages == 0 and failed_pages > 0:
            job.status = JobStatus.FAILED
            job.error_message = "All page inferences failed (Patram unavailable or unreadable pages)."
            analysis.status = AnalysisStatus.FAILED
            analysis.model_state = "SYNTHETIC_FIXTURE_MODE" if use_synthetic_fixture else "INFERENCE_FAILED"
        else:
            job.status = JobStatus.COMPLETED
            job.current_step = f"Extraction complete ({succeeded_pages} succeeded, {failed_pages} failed)"
            analysis.status = AnalysisStatus.COMPLETED
            analysis.model_state = "SYNTHETIC_FIXTURE_MODE" if use_synthetic_fixture else "PATRAM_CONNECTED"

        job.progress_pct = 1.0
        job.finished_at = datetime.now(timezone.utc)
        db.add(
            AuditEvent(
                user_id=user_id,
                analysis_id=analysis_id,
                event_type="EXTRACTION_COMPLETED" if job.status == JobStatus.COMPLETED else "EXTRACTION_FAILED",
                details={
                    "succeeded_pages": succeeded_pages,
                    "failed_pages": failed_pages,
                    "use_synthetic_fixture": use_synthetic_fixture,
                },
            )
        )
        await db.commit()

