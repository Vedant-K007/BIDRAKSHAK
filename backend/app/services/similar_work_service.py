"""Similar-Work Solver service: project extraction and tender-specific experience evaluation."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_event import AuditEvent
from app.models.document import Document, DocumentRole
from app.models.experience_certificate import ExperienceCertificate
from app.models.experience_evaluation import ExperienceEvaluation
from app.models.experience_project import ExperienceProject
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.schemas.similar_work import (
    ExperienceEvaluationResponse,
    ProjectInput,
    SimilarWorkSummaryResponse,
)

_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "must", "have", "shall",
    "similar", "work", "works", "project", "projects", "completed", "during", "last",
    "years", "year", "minimum", "value", "each", "inr", "crore", "lakh", "tender",
}


def _parse_inr(text: str | None) -> float | None:
    if not text:
        return None
    m = re.search(r"([\d,]+(?:\.\d+)?)\s*(crore|cr|lakh|lakhs)?", text, re.IGNORECASE)
    if not m:
        return None
    num = float(m.group(1).replace(",", ""))
    unit = (m.group(2) or "").lower()
    if unit in ("crore", "cr"):
        return num * 1e7
    if unit in ("lakh", "lakhs"):
        return num * 1e5
    return num


def _parse_year(date_raw: str | None) -> int | None:
    if not date_raw:
        return None
    m = re.search(r"\b(19\d{2}|20\d{2})\b", date_raw)
    return int(m.group(1)) if m else None


def _tokens(text: str | None) -> set[str]:
    if not text:
        return set()
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in _STOPWORDS}


async def extract_experience_projects(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
    projects_override: list[ProjectInput] | None = None,
) -> list[ExperienceProject]:
    await db.execute(delete(ExperienceEvaluation).where(ExperienceEvaluation.analysis_id == analysis_id))
    await db.execute(delete(ExperienceProject).where(ExperienceProject.analysis_id == analysis_id))
    await db.execute(delete(ExperienceCertificate).where(ExperienceCertificate.analysis_id == analysis_id))
    await db.flush()

    inputs = projects_override or []
    if not inputs:
        evs = (
            await db.execute(
                select(SupportingEvidence).where(
                    SupportingEvidence.analysis_id == analysis_id,
                    SupportingEvidence.doc_category == "EXPERIENCE_CERTIFICATE",
                )
            )
        ).scalars().all()
        for ev in evs:
            fields = ev.extracted_fields or {}
            inputs.append(
                ProjectInput(
                    document_id=ev.document_id,
                    page_number=ev.page_number,
                    project_name=str(fields.get("project_name") or f"Experience Record (p.{ev.page_number})"),
                    client_name=fields.get("client_name"),
                    client_category=fields.get("client_category"),
                    work_order_number=fields.get("work_order_number"),
                    project_description=str(fields.get("project_description") or ev.extracted_text),
                    start_date_raw=fields.get("start_date"),
                    completion_date_raw=fields.get("completion_date") or ev.valid_until_raw,
                    contract_value_raw=fields.get("contract_value") or fields.get("project_value"),
                    contract_value_inr=_parse_inr(str(fields.get("contract_value") or fields.get("project_value") or "")),
                    completed_value_inr=_parse_inr(str(fields.get("completed_value") or "")),
                    completion_status=str(fields.get("completion_status") or "UNKNOWN").upper(),  # type: ignore[arg-type]
                    work_order_ref=fields.get("work_order_ref"),
                    completion_cert_ref=fields.get("completion_cert_ref"),
                    source_text=ev.extracted_text,
                )
            )

        if not inputs:
            docs = (
                await db.execute(
                    select(Document).where(
                        Document.analysis_id == analysis_id,
                        Document.doc_role == DocumentRole.EXPERIENCE_CERTIFICATE,
                    )
                )
            ).scalars().all()
            for d in docs:
                inputs.append(
                    ProjectInput(
                        document_id=d.id,
                        page_number=1,
                        project_name=d.original_filename,
                        completion_status="UNKNOWN",
                        source_text=f"Uploaded document: {d.original_filename}",
                    )
                )

    created: list[ExperienceProject] = []
    for pi in inputs:
        cert = ExperienceCertificate(
            analysis_id=analysis_id,
            document_id=pi.document_id,
            page_number=pi.page_number,
            project_name=pi.project_name,
            extracted_value_raw=pi.contract_value_raw,
            extracted_value_inr=pi.contract_value_inr,
            completion_date_raw=pi.completion_date_raw,
            completion_status=pi.completion_status,
            project_description=pi.project_description,
        )
        db.add(cert)
        await db.flush()

        proj = ExperienceProject(
            analysis_id=analysis_id,
            certificate_id=cert.id,
            document_id=pi.document_id,
            page_number=pi.page_number,
            project_name=pi.project_name,
            client_name=pi.client_name,
            client_category=pi.client_category,
            work_order_number=pi.work_order_number,
            project_description=pi.project_description,
            start_date_raw=pi.start_date_raw,
            completion_date_raw=pi.completion_date_raw,
            contract_value_raw=pi.contract_value_raw,
            contract_value_inr=pi.contract_value_inr,
            completed_value_inr=pi.completed_value_inr,
            completion_status=pi.completion_status,
            work_order_ref=pi.work_order_ref,
            completion_cert_ref=pi.completion_cert_ref,
            source_text=pi.source_text,
        )
        db.add(proj)
        created.append(proj)

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="EXPERIENCE_PROJECTS_EXTRACTED",
            details={"project_count": len(created)},
        )
    )
    await db.commit()
    for p in created:
        await db.refresh(p)
    return created


async def evaluate_experience(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> SimilarWorkSummaryResponse:
    reqs = (
        await db.execute(
            select(TenderRequirement).where(
                TenderRequirement.analysis_id == analysis_id,
                TenderRequirement.category.in_(["EXPERIENCE", "TECHNICAL_ELIGIBILITY"]),
            )
        )
    ).scalars().all()
    exp_req = reqs[0] if reqs else None

    projects = (
        await db.execute(select(ExperienceProject).where(ExperienceProject.analysis_id == analysis_id))
    ).scalars().all()

    await db.execute(delete(ExperienceEvaluation).where(ExperienceEvaluation.analysis_id == analysis_id))
    await db.flush()

    req_text = " ".join(
        filter(None, [exp_req.extracted_value if exp_req else None, exp_req.source_text if exp_req else None])
    )
    req_low = req_text.lower()

    # Parse tender-specific rules without assuming aggregation
    count_m = re.search(r"\b(\d+)\s+(?:similar|completed)\s+(?:projects?|works?)", req_low)
    required_count = int(count_m.group(1)) if count_m else 1
    min_value_inr = _parse_inr(req_text)
    allow_aggregation = any(kw in req_low for kw in ("aggregat", "combined", "sum of"))
    allow_ongoing = "ongoing" in req_low
    win_m = re.search(r"last\s+(\d+)\s+years?", req_low)
    window_years = int(win_m.group(1)) if win_m else None
    req_gov = "government" in req_low or "psu" in req_low
    req_tokens = _tokens(req_text)
    current_year = datetime.now(timezone.utc).year

    eval_rows: list[ExperienceEvaluationResponse] = []
    qualified_count = 0

    for proj in projects:
        passed: list[str] = []
        failed: list[str] = []
        needs_review = False
        insufficient = False

        # 1. Completion status
        if proj.completion_status == "UNKNOWN":
            failed.append("completion_status:UNKNOWN")
            insufficient = True
        elif proj.completion_status != "COMPLETED" and not allow_ongoing:
            failed.append(f"completion_status:{proj.completion_status}")
        else:
            passed.append(f"completion_status:{proj.completion_status}")

        # 2. Supporting certificate / work order refs
        if not proj.work_order_ref and not proj.work_order_number:
            failed.append("work_order:MISSING")
            insufficient = True
        else:
            passed.append("work_order:PRESENT")

        if proj.completion_status == "COMPLETED" and not proj.completion_cert_ref:
            failed.append("completion_certificate:MISSING")
            insufficient = True
        elif proj.completion_cert_ref:
            passed.append("completion_certificate:PRESENT")

        # 3. Value check (no aggregation unless explicitly permitted)
        proj_val = proj.completed_value_inr or proj.contract_value_inr
        if min_value_inr is not None:
            if proj_val is None:
                failed.append("project_value:MISSING")
                insufficient = True
            elif proj_val >= min_value_inr:
                passed.append("project_value:MEETS_THRESHOLD")
            else:
                failed.append("project_value:BELOW_THRESHOLD")

        # 4. Date window check
        if window_years is not None:
            comp_yr = _parse_year(proj.completion_date_raw)
            if comp_yr is None:
                failed.append("date_window:MISSING_DATE")
                insufficient = True
            elif comp_yr < (current_year - window_years):
                failed.append(f"date_window:EXPIRED({comp_yr})")
            else:
                passed.append(f"date_window:WITHIN_{window_years}Y")

        # 5. Government/PSU client check
        if req_gov:
            cat_low = (proj.client_category or "").lower()
            if not cat_low:
                failed.append("client_category:UNKNOWN")
                needs_review = True
            elif any(k in cat_low for k in ("gov", "psu", "public")):
                passed.append("client_category:GOV_PSU")
            else:
                failed.append("client_category:NON_GOV")

        # 6. Transparent keyword/scope similarity check
        proj_tokens = _tokens(f"{proj.project_name} {proj.project_description or ''}")
        if req_tokens and proj_tokens:
            overlap = len(req_tokens & proj_tokens) / max(1, len(req_tokens))
            if overlap >= 0.35:
                passed.append(f"scope_similarity:RELEVANT({overlap:.2f})")
            elif overlap >= 0.15:
                failed.append(f"scope_similarity:AMBIGUOUS({overlap:.2f})")
                needs_review = True
            else:
                failed.append(f"scope_similarity:MISMATCH({overlap:.2f})")
        elif req_tokens:
            failed.append("scope_similarity:MISSING_DESC")
            insufficient = True

        # Determine final project outcome
        hard_fail = any(
            f.startswith(("completion_status:ONGOING", "project_value:BELOW", "date_window:EXPIRED", "client_category:NON_GOV", "scope_similarity:MISMATCH"))
            for f in failed
        )
        if hard_fail:
            status_val = "NOT_QUALIFIED"
        elif insufficient:
            status_val = "INSUFFICIENT_EVIDENCE"
        elif needs_review or failed:
            status_val = "SEND_FOR_REVIEW"
        else:
            status_val = "QUALIFIED"
            qualified_count += 1

        reason = (
            f"Project '{proj.project_name}' evaluated as {status_val}. "
            f"Passed: {len(passed)}, Failed/Missing: {', '.join(failed) if failed else 'None'}."
        )
        ev_row = ExperienceEvaluation(
            analysis_id=analysis_id,
            certificate_id=proj.certificate_id,
            requirement_id=exp_req.id if exp_req else None,
            qualification_status=status_val,
            reason=reason,
            checks_passed=passed,
            checks_failed=failed,
        )
        db.add(ev_row)
        await db.flush()
        await db.refresh(ev_row)
        eval_rows.append(
            ExperienceEvaluationResponse(
                id=ev_row.id,
                analysis_id=ev_row.analysis_id,
                certificate_id=ev_row.certificate_id,
                requirement_id=ev_row.requirement_id,
                project_name=proj.project_name,
                qualification_status=ev_row.qualification_status,
                reason=ev_row.reason,
                checks_passed=ev_row.checks_passed,
                checks_failed=ev_row.checks_failed,
                created_at=ev_row.created_at,
            )
        )

    if not projects:
        overall = "INSUFFICIENT_EVIDENCE"
    elif qualified_count >= required_count:
        overall = "QUALIFIED"
    elif any(e.qualification_status == "SEND_FOR_REVIEW" for e in eval_rows):
        overall = "SEND_FOR_REVIEW"
    elif any(e.qualification_status == "INSUFFICIENT_EVIDENCE" for e in eval_rows):
        overall = "INSUFFICIENT_EVIDENCE"
    else:
        overall = "NOT_QUALIFIED"

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="SIMILAR_WORK_EVALUATED",
            details={
                "overall_outcome": overall,
                "required_count": required_count,
                "qualified_count": qualified_count,
            },
        )
    )
    await db.commit()

    return SimilarWorkSummaryResponse(
        analysis_id=analysis_id,
        overall_outcome=overall,
        required_project_count=required_count,
        qualified_count=qualified_count,
        aggregation_allowed=allow_aggregation,
        tender_condition=req_text or None,
        evaluations=eval_rows,
    )

