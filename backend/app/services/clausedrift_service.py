"""ClauseDrift service: tender version management, clause diffing, and stale-decision re-evaluation."""

from __future__ import annotations

import difflib
import re
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppHTTPException
from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.clause_version import ClauseVersion
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.tender_clause import TenderClause
from app.models.tender_requirement import TenderRequirement
from app.models.tender_version import TenderVersion
from app.schemas.clausedrift import ClauseInput
from app.services.reliability_service import run_reliability_validation

_IMPACT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "EMD": ("emd", "earnest money", "bid security"),
    "TURNOVER": ("turnover", "annual turnover", "net worth", "financial"),
    "EXPERIENCE": ("experience", "similar work", "completed project", "work order"),
    "DEADLINE": ("deadline", "submission date", "last date", "due date", "opening date"),
    "CERTIFICATE": ("certificate", "gst", "udyam", "msme", "iso", "pan", "registration"),
    "TECHNICAL": ("specification", "technical", "equipment", "delivery", "warranty"),
    "ELIGIBILITY": ("eligibility", "eligible", "disqualification", "blacklist", "declaration"),
}

_VALUE_PATTERN = re.compile(
    r"(?:inr|rs\.?|₹)\s*[\d,]+(?:\.\d+)?(?:\s*(?:lakh|lakhs|crore|crores|cr))?|\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b|\b\d+\s*(?:years?|months?|days?|%)\b",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _detect_impact_category(text: str) -> str | None:
    low = text.lower()
    for cat, kws in _IMPACT_KEYWORDS.items():
        if any(kw in low for kw in kws):
            return cat
    return None


def _extract_values(text: str) -> list[str]:
    return [m.group(0).strip() for m in _VALUE_PATTERN.finditer(text)]


def _parse_clauses_from_text(page_text: str, page_number: int) -> list[ClauseInput]:
    lines = [ln.strip() for ln in page_text.splitlines() if ln.strip()]
    if not lines:
        return []
    clauses: list[ClauseInput] = []
    clause_re = re.compile(r"^(?:clause\s+)?(\d+(?:\.\d+)*)[.):\-\s]+(.+)$", re.IGNORECASE)
    for ln in lines:
        m = clause_re.match(ln)
        if m:
            clauses.append(
                ClauseInput(
                    clause_number=m.group(1),
                    clause_heading=m.group(2)[:80],
                    original_text=ln,
                    source_page=page_number,
                    extraction_status="EXTRACTED",
                )
            )
        elif len(ln) >= 20:
            clauses.append(
                ClauseInput(
                    clause_number=None,
                    clause_heading=ln[:80],
                    original_text=ln,
                    source_page=page_number,
                    extraction_status="EXTRACTED",
                )
            )
    return clauses


async def create_tender_version(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
    document_id: uuid.UUID,
    version_identifier: str,
    version_type: str,
    previous_version_id: uuid.UUID | None = None,
    supersession_note: str | None = None,
    clauses_override: list[ClauseInput] | None = None,
) -> TenderVersion:
    doc = (
        await db.execute(
            select(Document).where(Document.id == document_id, Document.analysis_id == analysis_id)
        )
    ).scalar_one_or_none()
    if doc is None:
        raise AppHTTPException(status_code=404, detail="Document not found in analysis.", error_code="DOC_NOT_FOUND")

    precedence_status = "ESTABLISHED"
    note_low = (supersession_note or "").lower()
    if version_type != "ORIGINAL_TENDER":
        if previous_version_id is None or any(
            kw in note_low for kw in ("unclear", "ambiguous", "contradict", "conflict")
        ):
            precedence_status = "AMBIGUOUS"

    tv = TenderVersion(
        analysis_id=analysis_id,
        document_id=doc.id,
        version_identifier=version_identifier,
        version_type=version_type,
        source_filename=doc.original_filename,
        document_hash=doc.sha256,
        page_count=doc.page_count,
        processing_status=doc.processing_status,
        previous_version_id=previous_version_id,
        precedence_status=precedence_status,
        supersession_note=supersession_note,
    )
    db.add(tv)
    await db.flush()

    reqs = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
    ).scalars().all()

    clause_inputs = clauses_override or []
    if not clause_inputs:
        pages = (
            await db.execute(
                select(DocumentPage)
                .where(DocumentPage.document_id == doc.id)
                .order_by(DocumentPage.page_number.asc())
            )
        ).scalars().all()
        for p in pages:
            if p.text_layer:
                clause_inputs.extend(_parse_clauses_from_text(p.text_layer, p.page_number))

    for ci in clause_inputs:
        norm = _normalize(ci.original_text)
        linked_req_id: uuid.UUID | None = None
        impact_cat = _detect_impact_category(ci.original_text)
        for r in reqs:
            r_name_low = r.requirement_name.lower()
            if (r.source_text and _normalize(r.source_text) in norm) or (
                impact_cat and impact_cat.lower() in r.category.lower()
            ) or (r_name_low in norm):
                linked_req_id = r.id
                break

        db.add(
            TenderClause(
                analysis_id=analysis_id,
                tender_version_id=tv.id,
                document_id=doc.id,
                clause_number=ci.clause_number,
                clause_heading=ci.clause_heading,
                original_text=ci.original_text,
                normalized_text=norm,
                source_page=ci.source_page,
                extraction_status=ci.extraction_status,
                linked_requirement_id=linked_req_id,
            )
        )

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="TENDER_VERSION_CREATED",
            details={
                "tender_version_id": str(tv.id),
                "version_identifier": version_identifier,
                "version_type": version_type,
                "precedence_status": precedence_status,
            },
        )
    )
    await db.commit()
    await db.refresh(tv)
    return tv


async def compare_tender_versions(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
    base_version_id: uuid.UUID,
    target_version_id: uuid.UUID,
) -> list[ClauseDiff]:
    base_v = (
        await db.execute(
            select(TenderVersion).where(
                TenderVersion.id == base_version_id, TenderVersion.analysis_id == analysis_id
            )
        )
    ).scalar_one_or_none()
    target_v = (
        await db.execute(
            select(TenderVersion).where(
                TenderVersion.id == target_version_id, TenderVersion.analysis_id == analysis_id
            )
        )
    ).scalar_one_or_none()
    if base_v is None or target_v is None:
        raise AppHTTPException(status_code=404, detail="Tender version not found.", error_code="VERSION_NOT_FOUND")

    base_clauses = (
        await db.execute(select(TenderClause).where(TenderClause.tender_version_id == base_version_id))
    ).scalars().all()
    target_clauses = (
        await db.execute(select(TenderClause).where(TenderClause.tender_version_id == target_version_id))
    ).scalars().all()

    # Clear prior diffs for this exact version pair so comparison is idempotent
    await db.execute(
        delete(ClauseDiff).where(
            ClauseDiff.analysis_id == analysis_id,
            ClauseDiff.base_version_id == base_version_id,
            ClauseDiff.target_version_id == target_version_id,
        )
    )

    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    dec_by_req = {d.requirement_id: d for d in decs}

    matched_base_ids: set[uuid.UUID] = set()
    diffs: list[ClauseDiff] = []

    for tc in target_clauses:
        best_bc: TenderClause | None = None
        best_ratio = 0.0
        ambiguous_candidates = 0

        # 1. Exact clause_number match
        if tc.clause_number:
            for bc in base_clauses:
                if bc.id not in matched_base_ids and bc.clause_number == tc.clause_number:
                    best_bc = bc
                    best_ratio = difflib.SequenceMatcher(None, bc.normalized_text, tc.normalized_text).ratio()
                    break

        # 2. Semantic/text similarity match if no exact clause_number match
        if best_bc is None:
            for bc in base_clauses:
                if bc.id in matched_base_ids:
                    continue
                ratio = difflib.SequenceMatcher(None, bc.normalized_text, tc.normalized_text).ratio()
                if ratio >= 0.35:
                    ambiguous_candidates += 1
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_bc = bc

        if best_bc is None or best_ratio < 0.30:
            classification = "ADDED"
            summary = f"Added clause {tc.clause_number or ''} on page {tc.source_page}."
            prev_text = None
            prev_page = None
            prev_id = None
            changed_vals = {"new_values": _extract_values(tc.original_text)}
            req_id = tc.linked_requirement_id
        else:
            matched_base_ids.add(best_bc.id)
            prev_id = best_bc.id
            prev_text = best_bc.original_text
            prev_page = best_bc.source_page
            req_id = tc.linked_requirement_id or best_bc.linked_requirement_id
            changed_vals = {
                "previous_values": _extract_values(best_bc.original_text),
                "new_values": _extract_values(tc.original_text),
            }

            if tc.normalized_text == best_bc.normalized_text and tc.clause_number == best_bc.clause_number:
                classification = "UNCHANGED"
                summary = f"Clause {tc.clause_number or ''} unchanged."
            elif best_ratio >= 0.92 and tc.clause_number != best_bc.clause_number:
                classification = "RENUMBERED"
                summary = f"Clause renumbered from {best_bc.clause_number} to {tc.clause_number}."
            elif (
                target_v.precedence_status == "AMBIGUOUS"
                or tc.extraction_status == "UNCERTAIN"
                or (best_ratio < 0.45 and ambiguous_candidates > 1)
            ):
                classification = "AMBIGUOUS"
                summary = f"Ambiguous change or unclear precedence for clause {tc.clause_number or ''}."
            else:
                classification = "MODIFIED"
                summary = (
                    f"Clause {tc.clause_number or ''} modified between p.{best_bc.source_page} "
                    f"and p.{tc.source_page}."
                )

        if target_v.precedence_status == "AMBIGUOUS" and classification in {"MODIFIED", "REMOVED"}:
            prec_status = "AMBIGUOUS"
        else:
            prec_status = "AMBIGUOUS" if classification == "AMBIGUOUS" else "CLEAR"

        impacted_cat = _detect_impact_category(tc.original_text) or (
            _detect_impact_category(prev_text) if prev_text else None
        )
        aff_dec = dec_by_req.get(req_id) if req_id else None
        is_material = classification in {"MODIFIED", "REMOVED", "AMBIGUOUS", "ADDED"}
        stale_flag = bool(aff_dec is not None and is_material)

        if stale_flag and aff_dec is not None:
            issues = list(aff_dec.unresolved_issues or [])
            if "STALE_BY_CLAUSEDRIFT" not in issues:
                issues.append("STALE_BY_CLAUSEDRIFT")
                aff_dec.unresolved_issues = issues
            db.add(
                ClauseVersion(
                    requirement_id=req_id,  # type: ignore[arg-type]
                    version_index=2,
                    document_name=target_v.source_filename,
                    page_number=tc.source_page,
                    value=", ".join(_extract_values(tc.original_text)) or None,
                    clause_text=tc.original_text,
                    effective_status="PENDING_REVIEW" if prec_status == "AMBIGUOUS" else "EFFECTIVE",
                    is_superseded=False,
                )
            )

        diff = ClauseDiff(
            analysis_id=analysis_id,
            base_version_id=base_version_id,
            target_version_id=target_version_id,
            previous_clause_id=prev_id,
            new_clause_id=tc.id,
            change_classification=classification,
            previous_text=prev_text,
            new_text=tc.original_text,
            previous_source_page=prev_page,
            new_source_page=tc.source_page,
            change_summary=summary.strip(),
            changed_values=changed_vals,
            impacted_category=impacted_cat,
            affected_requirement_id=req_id,
            affected_decision_id=aff_dec.id if aff_dec else None,
            stale_decision_flagged=stale_flag,
            precedence_status=prec_status,
            review_status="PENDING" if is_material else "REVIEWED",
        )
        db.add(diff)
        diffs.append(diff)

    # Removed clauses from base_version
    for bc in base_clauses:
        if bc.id in matched_base_ids:
            continue
        req_id = bc.linked_requirement_id
        aff_dec = dec_by_req.get(req_id) if req_id else None
        stale_flag = aff_dec is not None
        if stale_flag and aff_dec is not None:
            issues = list(aff_dec.unresolved_issues or [])
            if "STALE_BY_CLAUSEDRIFT" not in issues:
                issues.append("STALE_BY_CLAUSEDRIFT")
                aff_dec.unresolved_issues = issues

        diff = ClauseDiff(
            analysis_id=analysis_id,
            base_version_id=base_version_id,
            target_version_id=target_version_id,
            previous_clause_id=bc.id,
            new_clause_id=None,
            change_classification="REMOVED",
            previous_text=bc.original_text,
            new_text=None,
            previous_source_page=bc.source_page,
            new_source_page=None,
            change_summary=f"Removed clause {bc.clause_number or ''} from p.{bc.source_page}.",
            changed_values={"previous_values": _extract_values(bc.original_text)},
            impacted_category=_detect_impact_category(bc.original_text),
            affected_requirement_id=req_id,
            affected_decision_id=aff_dec.id if aff_dec else None,
            stale_decision_flagged=stale_flag,
            precedence_status="AMBIGUOUS" if target_v.precedence_status == "AMBIGUOUS" else "CLEAR",
            review_status="PENDING",
        )
        db.add(diff)
        diffs.append(diff)

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="CLAUSEDRIFT_COMPARISON_COMPLETED",
            details={
                "base_version_id": str(base_version_id),
                "target_version_id": str(target_version_id),
                "diff_count": len(diffs),
            },
        )
    )
    await db.commit()
    for d in diffs:
        await db.refresh(d)
    return diffs


async def reevaluate_diff_decision(
    db: AsyncSession,
    *,
    diff_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ClauseDiff:
    diff = (await db.execute(select(ClauseDiff).where(ClauseDiff.id == diff_id))).scalar_one_or_none()
    if diff is None:
        raise AppHTTPException(status_code=404, detail="Clause diff not found.", error_code="DIFF_NOT_FOUND")

    if diff.affected_requirement_id is not None:
        req = (
            await db.execute(
                select(TenderRequirement).where(TenderRequirement.id == diff.affected_requirement_id)
            )
        ).scalar_one_or_none()
        old_dec = None
        if diff.affected_decision_id is not None:
            old_dec = (
                await db.execute(
                    select(ComplianceDecision).where(ComplianceDecision.id == diff.affected_decision_id)
                )
            ).scalar_one_or_none()

        if req is not None and diff.new_text:
            new_vals = _extract_values(diff.new_text)
            if new_vals:
                req.extracted_value = new_vals[0]
            req.source_text = diff.new_text
            if diff.new_source_page:
                req.source_page = diff.new_source_page

        if old_dec is not None:
            old_dec.is_current = False
            next_decision = "SEND_FOR_REVIEW" if diff.precedence_status == "AMBIGUOUS" else "SEND_FOR_REVIEW"
            new_dec = ComplianceDecision(
                analysis_id=diff.analysis_id,
                requirement_id=old_dec.requirement_id,
                supporting_evidence_id=old_dec.supporting_evidence_id,
                previous_decision_id=old_dec.id,
                decision=next_decision,
                verification_result="CLAUSEDRIFT_REEVALUATED",
                reason=f"Re-evaluated after {diff.change_classification} amendment: {diff.change_summary}",
                recommended_action="Verify bidder supporting evidence against amended tender clause.",
                validation_checks=list(old_dec.validation_checks or []) + ["clausedrift_reevaluation"],
                unresolved_issues=["AMENDMENT_REQUIRES_VERIFICATION"],
                is_synthetic_fixture=old_dec.is_synthetic_fixture,
                is_current=True,
            )
            db.add(new_dec)
            await db.flush()
            await db.refresh(new_dec)
            diff.affected_decision_id = new_dec.id

    diff.review_status = "RE_EVALUATED"
    diff.stale_decision_flagged = False
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=diff.analysis_id,
            event_type="CLAUSEDRIFT_REEVALUATION_COMPLETED",
            details={"diff_id": str(diff.id), "affected_decision_id": str(diff.affected_decision_id)},
        )
    )
    await db.commit()
    await run_reliability_validation(db, analysis_id=diff.analysis_id, user_id=user_id)
    await db.refresh(diff)
    return diff

