"""Pre-Bid Query Generator service: grounded query generation, lifecycle, and response handling."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppHTTPException
from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document
from app.models.prebid_query import PreBidQuery
from app.models.prebid_query_response import PreBidQueryResponseRecord
from app.models.tender_requirement import TenderRequirement
from app.services.reliability_service import run_reliability_validation


def _extract_explicit_query_deadline(reqs: list[TenderRequirement]) -> str | None:
    """Return official query deadline ONLY if explicitly stated in extracted requirements."""
    for r in reqs:
        key_low = f"{r.requirement_key} {r.requirement_name}".lower()
        if any(k in key_low for k in ("clarification_deadline", "pre_bid", "pre-bid", "query_deadline")):
            if r.extraction_status == "EXTRACTED" and r.extracted_value:
                return r.extracted_value
    return None


async def generate_prebid_queries(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[PreBidQuery]:
    reqs = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
    ).scalars().all()
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    diffs = (
        await db.execute(select(ClauseDiff).where(ClauseDiff.analysis_id == analysis_id))
    ).scalars().all()
    docs = {
        d.id: d
        for d in (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    }
    existing = (
        await db.execute(select(PreBidQuery).where(PreBidQuery.analysis_id == analysis_id))
    ).scalars().all()

    dec_by_req = {d.requirement_id: d for d in decs}
    diff_by_req = {d.affected_requirement_id: d for d in diffs if d.affected_requirement_id}
    existing_keys = {(q.requirement_id, q.issue_category) for q in existing}
    explicit_deadline = _extract_explicit_query_deadline(list(reqs))

    created: list[PreBidQuery] = []

    for req in reqs:
        dec = dec_by_req.get(req.id)
        diff = diff_by_req.get(req.id)

        # Skip if a clear corrigendum already resolved this requirement without ambiguity
        if diff is not None and diff.change_classification == "MODIFIED" and diff.precedence_status == "CLEAR" and diff.review_status == "RE_EVALUATED":
            continue

        is_ambiguous = (
            req.extraction_status == "AMBIGUOUS"
            or req.evidence_type == "INFERRED"
            or req.review_flag
            or (dec is not None and dec.decision == "SEND_FOR_REVIEW")
            or (diff is not None and (diff.change_classification == "AMBIGUOUS" or diff.precedence_status == "AMBIGUOUS"))
        )
        if not is_ambiguous:
            continue

        issue_cat = (
            "AMBIGUOUS_CORRIGENDUM"
            if (diff is not None and diff.precedence_status == "AMBIGUOUS")
            else f"AMBIGUOUS_{req.category}"
        )
        if (req.id, issue_cat) in existing_keys:
            continue

        src_doc = docs.get(req.source_document_id) if req.source_document_id else None
        has_source = bool(src_doc is not None and req.source_page is not None and (req.source_text or "").strip())

        if not has_source:
            review_status = "NEEDS_REVIEW"
            ambiguity = (
                f"Requirement '{req.requirement_name}' is flagged for clarification, but its exact "
                "source clause or page reference could not be verified."
            )
            draft_q = (
                f"[DRAFT — MANUAL VERIFICATION REQUIRED] Please verify the tender clause for "
                f"'{req.requirement_name}' before requesting clarification from the procuring authority."
            )
        else:
            review_status = "DRAFT"
            ambiguity = (
                f"Requirement '{req.requirement_name}' ({req.category}) contains unclear or "
                f"interpretation-dependent wording: \"{req.source_text}\"."
            )
            draft_q = (
                f"[DRAFT] With reference to '{req.requirement_name}' on page {req.source_page} "
                f"(\"{(req.source_text or '')[:180]}\"), could the procuring authority please clarify "
                f"the exact compliance criteria and acceptable supporting documentation?"
            )

        q = PreBidQuery(
            analysis_id=analysis_id,
            requirement_id=req.id,
            issue_category=issue_cat,
            exact_clause=req.source_text,
            source_document=src_doc.original_filename if src_doc else None,
            source_page=req.source_page,
            ambiguity_summary=ambiguity,
            why_needed="Clarification prevents misinterpretation that could lead to bid rejection.",
            draft_question=draft_q,
            potential_impact=f"Affects '{req.requirement_name}' compliance decision ({dec.decision if dec else 'UNVERIFIED'}).",
            official_query_deadline=explicit_deadline,
            review_status=review_status,
            affected_by_amendment=bool(diff is not None),
        )
        db.add(q)
        created.append(q)
        existing_keys.add((req.id, issue_cat))

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="PREBID_QUERIES_GENERATED",
            details={"created_count": len(created)},
        )
    )
    await db.commit()
    for q in created:
        await db.refresh(q)
    return list(existing) + created


async def transition_query_status(
    db: AsyncSession,
    *,
    query_id: uuid.UUID,
    user_id: uuid.UUID,
    new_status: str,
    event_type: str,
) -> PreBidQuery:
    q = (await db.execute(select(PreBidQuery).where(PreBidQuery.id == query_id))).scalar_one_or_none()
    if q is None:
        raise AppHTTPException(status_code=404, detail="Pre-bid query not found.", error_code="QUERY_NOT_FOUND")
    prev_status = q.review_status
    q.review_status = new_status
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=q.analysis_id,
            event_type=event_type,
            details={"query_id": str(q.id), "from": prev_status, "to": new_status},
        )
    )
    await db.commit()
    await db.refresh(q)
    return q


async def record_clarification_response(
    db: AsyncSession,
    *,
    query_id: uuid.UUID,
    user_id: uuid.UUID,
    response_text: str,
    response_source: str,
    response_date_raw: str | None,
    resolves_ambiguity: bool,
) -> PreBidQueryResponseRecord:
    q = (await db.execute(select(PreBidQuery).where(PreBidQuery.id == query_id))).scalar_one_or_none()
    if q is None:
        raise AppHTTPException(status_code=404, detail="Pre-bid query not found.", error_code="QUERY_NOT_FOUND")

    rec = PreBidQueryResponseRecord(
        analysis_id=q.analysis_id,
        query_id=q.id,
        recorded_by_user_id=user_id,
        response_text=response_text,
        response_source=response_source,
        response_date_raw=response_date_raw,
        resolves_ambiguity=resolves_ambiguity,
    )
    db.add(rec)
    q.review_status = "RESOLVED" if resolves_ambiguity else "RESPONSE_RECEIVED"

    if q.requirement_id is not None:
        dec = (
            await db.execute(
                select(ComplianceDecision).where(
                    ComplianceDecision.requirement_id == q.requirement_id,
                    ComplianceDecision.is_current.is_(True),
                )
            )
        ).scalar_one_or_none()
        if dec is not None:
            dec.user_review_note = (
                f"Authority clarification ({response_source}): {response_text[:300]}"
            )
            # Never auto-upgrade to ACCEPT on an informal or unresolved response
            if not resolves_ambiguity and dec.decision == "ACCEPT":
                dec.decision = "SEND_FOR_REVIEW"

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=q.analysis_id,
            event_type="PREBID_RESPONSE_RECORDED",
            details={
                "query_id": str(q.id),
                "resolves_ambiguity": resolves_ambiguity,
                "response_source": response_source,
            },
        )
    )
    await db.commit()
    await run_reliability_validation(db, analysis_id=q.analysis_id, user_id=user_id)
    await db.refresh(rec)
    return rec

