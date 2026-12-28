"""Zero Silent Errors Reliability validation, findings, provenance, and human override endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.audit_event import AuditEvent
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document
from app.models.reliability_finding import ReliabilityFinding
from app.models.reliability_validation import ReliabilityValidationRecord
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.models.user import User
from app.schemas.reliability import (
    DecisionOverrideRequest,
    DecisionProvenanceResponse,
    ReliabilityDashboardResponse,
    ReliabilityFindingResponse,
    ResolveFindingRequest,
)
from app.services.reliability_service import (
    get_reliability_dashboard,
    run_reliability_validation,
)

router = APIRouter(tags=["Zero Silent Errors Reliability"])


@router.post(
    "/analyses/{analysis_id}/reliability/validate",
    response_model=ReliabilityDashboardResponse,
    summary="Run independent Zero Silent Errors validation on compliance decisions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def validate_analysis_reliability(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReliabilityDashboardResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await run_reliability_validation(db, analysis_id=analysis_id, user_id=current_user.id)


@router.get(
    "/analyses/{analysis_id}/reliability/dashboard",
    response_model=ReliabilityDashboardResponse,
    summary="Get real reliability monitoring metrics for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def reliability_dashboard(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReliabilityDashboardResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await get_reliability_dashboard(db, analysis_id=analysis_id)


@router.get(
    "/analyses/{analysis_id}/reliability/findings",
    response_model=list[ReliabilityFindingResponse],
    summary="List reliability findings with severity, reason code, and resolution filters",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_reliability_findings(
    analysis_id: uuid.UUID,
    severity: str | None = Query(default=None),
    reason_code: str | None = Query(default=None),
    resolution_status: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ReliabilityFindingResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    q = select(ReliabilityFinding).where(ReliabilityFinding.analysis_id == analysis_id)
    if severity:
        q = q.where(ReliabilityFinding.severity == severity)
    if reason_code:
        q = q.where(ReliabilityFinding.reason_code == reason_code)
    if resolution_status:
        q = q.where(ReliabilityFinding.resolution_status == resolution_status)
    rows = (await db.execute(q.order_by(ReliabilityFinding.created_at.desc()))).scalars().all()
    return [ReliabilityFindingResponse.model_validate(r) for r in rows]


@router.get(
    "/reliability/findings/{finding_id}",
    response_model=ReliabilityFindingResponse,
    summary="Get a single reliability finding",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_reliability_finding(
    finding_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReliabilityFindingResponse:
    rf = (
        await db.execute(select(ReliabilityFinding).where(ReliabilityFinding.id == finding_id))
    ).scalar_one_or_none()
    if rf is None:
        raise AppHTTPException(status_code=404, detail="Reliability finding not found.", error_code="FINDING_NOT_FOUND")
    await _get_owned_analysis(db, rf.analysis_id, current_user)
    return ReliabilityFindingResponse.model_validate(rf)


@router.post(
    "/reliability/findings/{finding_id}/resolve",
    response_model=ReliabilityFindingResponse,
    summary="Mark a reliability finding as RESOLVED with reviewer note (audit-logged)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def resolve_reliability_finding(
    finding_id: uuid.UUID,
    payload: ResolveFindingRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReliabilityFindingResponse:
    rf = (
        await db.execute(select(ReliabilityFinding).where(ReliabilityFinding.id == finding_id))
    ).scalar_one_or_none()
    if rf is None:
        raise AppHTTPException(status_code=404, detail="Reliability finding not found.", error_code="FINDING_NOT_FOUND")
    await _get_owned_analysis(db, rf.analysis_id, current_user)

    rf.resolution_status = "RESOLVED"
    rf.resolved_by_user_id = current_user.id
    rf.resolved_at = datetime.now(timezone.utc)
    rf.resolution_note = payload.resolution_note
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=rf.analysis_id,
            event_type="RELIABILITY_FINDING_RESOLVED",
            details={"finding_id": str(rf.id), "reason_code": rf.reason_code, "note": payload.resolution_note},
        )
    )
    await db.flush()
    await db.refresh(rf)
    return ReliabilityFindingResponse.model_validate(rf)


@router.get(
    "/analyses/{analysis_id}/reliability/provenance",
    response_model=list[DecisionProvenanceResponse],
    summary="List explainable validation provenance records for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_provenance(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DecisionProvenanceResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    vals = (
        await db.execute(
            select(ReliabilityValidationRecord).where(ReliabilityValidationRecord.analysis_id == analysis_id)
        )
    ).scalars().all()
    reqs = {
        r.id: r
        for r in (
            await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
        ).scalars().all()
    }
    decs = {
        d.id: d
        for d in (
            await db.execute(select(ComplianceDecision).where(ComplianceDecision.analysis_id == analysis_id))
        ).scalars().all()
    }
    evs = {
        e.id: e
        for e in (
            await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))
        ).scalars().all()
    }
    docs = {
        doc.id: doc
        for doc in (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    }

    out: list[DecisionProvenanceResponse] = []
    for v in vals:
        req = reqs.get(v.requirement_id)
        dec = decs.get(v.decision_id)
        ev = evs.get(dec.supporting_evidence_id) if dec and dec.supporting_evidence_id else None
        ev_doc = docs.get(ev.document_id) if ev else None
        out.append(
            DecisionProvenanceResponse(
                id=v.id,
                analysis_id=v.analysis_id,
                decision_id=v.decision_id,
                requirement_id=v.requirement_id,
                requirement_name=req.requirement_name if req else "Unknown",
                tender_clause=req.source_text if req else None,
                tender_source_page=req.source_page if req else None,
                supporting_document=ev_doc.original_filename if ev_doc else None,
                supporting_page=ev.page_number if ev else None,
                proposed_decision=v.proposed_decision,
                validated_decision=v.validated_decision,
                was_downgraded=v.was_downgraded,
                downgrade_reason=v.downgrade_reason,
                validation_checks=v.validation_checks,
                failed_checks=v.failed_checks,
                reason_codes=v.reason_codes,
                rule_version=v.rule_version,
                human_override_decision=v.human_override_decision,
                human_override_reason=v.human_override_reason,
                human_override_at=v.human_override_at,
                created_at=v.created_at,
            )
        )
    return out


@router.post(
    "/reliability/decisions/{decision_id}/override",
    response_model=DecisionProvenanceResponse,
    summary="Record a separate human reviewer override without overwriting system validation",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def override_decision(
    decision_id: uuid.UUID,
    payload: DecisionOverrideRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DecisionProvenanceResponse:
    val = (
        await db.execute(
            select(ReliabilityValidationRecord).where(ReliabilityValidationRecord.decision_id == decision_id)
        )
    ).scalar_one_or_none()
    if val is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reliability validation record not found for this decision.",
            error_code="VALIDATION_RECORD_NOT_FOUND",
        )
    await _get_owned_analysis(db, val.analysis_id, current_user)

    val.human_override_decision = payload.override_decision
    val.human_override_by = current_user.id
    val.human_override_at = datetime.now(timezone.utc)
    val.human_override_reason = payload.override_reason

    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=val.analysis_id,
            event_type="RELIABILITY_HUMAN_OVERRIDE",
            details={
                "decision_id": str(decision_id),
                "system_validated_decision": val.validated_decision,
                "human_override_decision": payload.override_decision,
                "reason": payload.override_reason,
            },
        )
    )
    await db.flush()
    all_prov = await list_provenance(val.analysis_id, current_user, db)
    return next(p for p in all_prov if p.id == val.id)

