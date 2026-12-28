"""Contradiction Radar service: cross-document discrepancy detection and review."""

from __future__ import annotations

import re
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppHTTPException
from app.models.audit_event import AuditEvent
from app.models.contradiction import Contradiction
from app.models.contradiction_review import ContradictionReview
from app.models.document import Document
from app.models.experience_project import ExperienceProject
from app.models.supporting_evidence import SupportingEvidence
from app.schemas.contradiction import ContradictionResponse, ContradictionReviewResponse
from app.services.reliability_service import run_reliability_validation

_IDENTITY_FIELDS = ("business_name", "gstin", "registration_number", "address")
_FINANCIAL_FIELDS = ("annual_turnover", "contract_value")
_DATE_FIELDS = ("expiry_date", "completion_date", "incorporation_date")


def _normalize_value(field_key: str, raw: str) -> str:
    """Normalize harmless formatting variations (case, spacing, punctuation) without hiding real conflicts."""
    s = raw.strip().lower()
    if field_key in ("gstin", "registration_number"):
        return re.sub(r"[\s\-_]+", "", s)
    if field_key == "business_name":
        s = re.sub(r"[.,]+", "", s)
        s = re.sub(r"\s+", " ", s)
        s = s.replace("private limited", "pvt ltd").replace("pvt ltd", "pvt ltd")
        return s.strip()
    return re.sub(r"\s+", " ", s)


def _category_and_severity(field_key: str) -> tuple[str, str]:
    if field_key in _IDENTITY_FIELDS:
        sev = "CRITICAL" if field_key in ("business_name", "gstin", "registration_number") else "MEDIUM"
        return "IDENTITY_MISMATCH", sev
    if field_key in _FINANCIAL_FIELDS:
        return "FINANCIAL_MISMATCH", "HIGH"
    if field_key in _DATE_FIELDS:
        return "DATE_CONFLICT", "HIGH"
    return "PROJECT_DETAIL_MISMATCH", "MEDIUM"


async def detect_contradictions(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> list[ContradictionResponse]:
    evs = (
        await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))
    ).scalars().all()
    projects = (
        await db.execute(select(ExperienceProject).where(ExperienceProject.analysis_id == analysis_id))
    ).scalars().all()
    docs = {
        d.id: d
        for d in (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    }

    await db.execute(delete(Contradiction).where(Contradiction.analysis_id == analysis_id))
    await db.flush()

    # Collect observations per field_key: list of (doc_id, page, raw_value)
    observations: dict[str, list[tuple[uuid.UUID | None, int, str]]] = {}

    for ev in evs:
        fields = ev.extracted_fields or {}
        for fk in _IDENTITY_FIELDS + _FINANCIAL_FIELDS + _DATE_FIELDS:
            val = fields.get(fk)
            if val is not None and str(val).strip():
                observations.setdefault(fk, []).append((ev.document_id, ev.page_number, str(val).strip()))

    for proj in projects:
        if proj.contract_value_raw:
            observations.setdefault("contract_value", []).append(
                (proj.document_id, proj.page_number, proj.contract_value_raw.strip())
            )
        if proj.completion_date_raw:
            observations.setdefault("completion_date", []).append(
                (proj.document_id, proj.page_number, proj.completion_date_raw.strip())
            )

    created: list[Contradiction] = []
    for fk, obs in observations.items():
        if len(obs) < 2:
            continue
        first_doc, first_page, first_val = obs[0]
        first_norm = _normalize_value(fk, first_val)
        for doc_b, page_b, val_b in obs[1:]:
            if _normalize_value(fk, val_b) != first_norm:
                cat, sev = _category_and_severity(fk)
                c = Contradiction(
                    analysis_id=analysis_id,
                    field_category=cat,
                    field_key=fk,
                    severity=sev,
                    doc_a_id=first_doc,
                    page_a=first_page,
                    value_a=first_val,
                    doc_b_id=doc_b,
                    page_b=page_b,
                    value_b=val_b,
                    explanation=(
                        f"Conflicting '{fk}' values detected: '{first_val}' (p.{first_page}) "
                        f"vs '{val_b}' (p.{page_b})."
                    ),
                    resolution_status="OPEN",
                )
                db.add(c)
                created.append(c)
                break

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="CONTRADICTION_DETECTION_RUN",
            details={"contradictions_detected": len(created)},
        )
    )
    await db.commit()

    if created:
        await run_reliability_validation(db, analysis_id=analysis_id, user_id=user_id)

    out: list[ContradictionResponse] = []
    for c in created:
        await db.refresh(c)
        item = ContradictionResponse.model_validate(c)
        item.doc_a_name = docs[c.doc_a_id].original_filename if c.doc_a_id and c.doc_a_id in docs else None
        item.doc_b_name = docs[c.doc_b_id].original_filename if c.doc_b_id and c.doc_b_id in docs else None
        out.append(item)
    return out


async def list_contradictions(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
) -> list[ContradictionResponse]:
    rows = (
        await db.execute(select(Contradiction).where(Contradiction.analysis_id == analysis_id))
    ).scalars().all()
    docs = {
        d.id: d
        for d in (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    }
    out: list[ContradictionResponse] = []
    for c in rows:
        item = ContradictionResponse.model_validate(c)
        item.doc_a_name = docs[c.doc_a_id].original_filename if c.doc_a_id and c.doc_a_id in docs else None
        item.doc_b_name = docs[c.doc_b_id].original_filename if c.doc_b_id and c.doc_b_id in docs else None
        out.append(item)
    return out


async def review_contradiction(
    db: AsyncSession,
    *,
    contradiction_id: uuid.UUID,
    user_id: uuid.UUID,
    review_note: str,
    resolution_status: str,
    reevaluation_requested: bool,
) -> ContradictionReviewResponse:
    c = (await db.execute(select(Contradiction).where(Contradiction.id == contradiction_id))).scalar_one_or_none()
    if c is None:
        raise AppHTTPException(status_code=404, detail="Contradiction not found.", error_code="CONTRADICTION_NOT_FOUND")

    c.resolution_status = resolution_status
    rev = ContradictionReview(
        analysis_id=c.analysis_id,
        contradiction_id=c.id,
        reviewer_user_id=user_id,
        review_note=review_note,
        resolution_status=resolution_status,
        reevaluation_requested=reevaluation_requested,
    )
    db.add(rev)
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=c.analysis_id,
            event_type="CONTRADICTION_REVIEWED",
            details={
                "contradiction_id": str(c.id),
                "resolution_status": resolution_status,
                "reevaluation_requested": reevaluation_requested,
            },
        )
    )
    await db.commit()
    await db.refresh(rev)

    if reevaluation_requested:
        await run_reliability_validation(db, analysis_id=c.analysis_id, user_id=user_id)

    return ContradictionReviewResponse.model_validate(rev)

