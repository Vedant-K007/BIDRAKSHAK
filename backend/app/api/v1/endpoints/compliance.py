"""Compliance analysis, decision matrix, and bidder evidence endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.api.v1.endpoints.documents import get_job_session_factory
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis
from app.models.audit_event import AuditEvent
from app.models.compliance_decision import ComplianceDecision
from app.models.document import Document
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.models.user import User
from app.schemas.compliance import (
    ComplianceMatrixRowResponse,
    ComplianceReviewRequest,
    ComplianceRunRequest,
    ComplianceSummaryResponse,
    EvidenceReviewRequest,
    SupportingEvidenceResponse,
)
from app.schemas.document import ProcessingJobResponse
from app.services.compliance_service import run_compliance_analysis_job

router = APIRouter(tags=["Compliance & Evidence"])


@router.post(
    "/analyses/{analysis_id}/compliance/run",
    response_model=ProcessingJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start or re-run bidder evidence extraction and compliance evaluation",
    responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def start_compliance_analysis(
    analysis_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: ComplianceRunRequest = ComplianceRunRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    job_factory=Depends(get_job_session_factory),
) -> ProcessingJobResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    req_count = (
        await db.execute(select(TenderRequirement.id).where(TenderRequirement.analysis_id == analysis.id))
    ).scalars().all()
    if not req_count:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Run tender requirement extraction before running compliance analysis.",
            error_code="NO_REQUIREMENTS",
        )

    job = ProcessingJob(
        analysis_id=analysis.id,
        status=JobStatus.UPLOADED,
        progress_pct=0.05,
        current_step="Queued for compliance analysis",
    )
    db.add(job)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="COMPLIANCE_ANALYSIS_STARTED",
            details={"use_synthetic_fixture": payload.use_synthetic_fixture},
        )
    )
    await db.flush()
    await db.refresh(job)

    background_tasks.add_task(
        run_compliance_analysis_job,
        job_id=job.id,
        analysis_id=analysis.id,
        user_id=current_user.id,
        use_synthetic_fixture=payload.use_synthetic_fixture,
        session_factory=job_factory,
    )
    return ProcessingJobResponse.model_validate(job)


@router.get(
    "/analyses/{analysis_id}/compliance/summary",
    response_model=ComplianceSummaryResponse,
    summary="Get real backend-derived compliance summary statistics",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_compliance_summary(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ComplianceSummaryResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis.id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    contradictions = (
        await db.execute(
            select(SupportingEvidence).where(
                SupportingEvidence.analysis_id == analysis.id,
                SupportingEvidence.contradicts.is_(True),
            )
        )
    ).scalars().all()

    return ComplianceSummaryResponse(
        analysis_id=analysis.id,
        is_synthetic_fixture=any(d.is_synthetic_fixture for d in decs) or analysis.is_synthetic_fixture,
        total_requirements=len(decs),
        accepted_count=sum(1 for d in decs if d.decision == "ACCEPT"),
        review_count=sum(1 for d in decs if d.decision == "SEND_FOR_REVIEW"),
        abstained_count=sum(1 for d in decs if d.decision == "ABSTAIN"),
        missing_evidence_count=sum(1 for d in decs if d.verification_result == "MISSING_EVIDENCE"),
        potential_disqualifications=sum(
            1
            for d in decs
            if d.verification_result in ("TURNOVER_BELOW_THRESHOLD", "CERTIFICATE_EXPIRED", "EMD_AMOUNT_MISMATCH", "PROJECT_VALUE_BELOW_THRESHOLD")
        ),
        unresolved_contradictions=len(contradictions),
    )


async def _build_matrix_rows(
    db: AsyncSession, decs: list[ComplianceDecision]
) -> list[ComplianceMatrixRowResponse]:
    if not decs:
        return []
    req_ids = {d.requirement_id for d in decs}
    reqs = {
        r.id: r
        for r in (
            await db.execute(select(TenderRequirement).where(TenderRequirement.id.in_(req_ids)))
        ).scalars().all()
    }
    ev_ids = {d.supporting_evidence_id for d in decs if d.supporting_evidence_id}
    evs = (
        {
            e.id: e
            for e in (
                await db.execute(select(SupportingEvidence).where(SupportingEvidence.id.in_(ev_ids)))
            ).scalars().all()
        }
        if ev_ids
        else {}
    )
    doc_ids = {e.document_id for e in evs.values()}
    docs = (
        {
            doc.id: doc
            for doc in (await db.execute(select(Document).where(Document.id.in_(doc_ids)))).scalars().all()
        }
        if doc_ids
        else {}
    )

    rows: list[ComplianceMatrixRowResponse] = []
    for d in decs:
        req = reqs.get(d.requirement_id)
        if req is None:
            continue
        ev = evs.get(d.supporting_evidence_id) if d.supporting_evidence_id else None
        doc = docs.get(ev.document_id) if ev else None
        rows.append(
            ComplianceMatrixRowResponse(
                id=d.id,
                analysis_id=d.analysis_id,
                requirement_id=req.id,
                requirement_key=req.requirement_key,
                requirement_name=req.requirement_name,
                category=req.category,
                tender_condition=req.extracted_value,
                tender_source_document_id=req.source_document_id,
                tender_source_page=req.source_page,
                tender_source_text=req.source_text,
                supporting_evidence_id=ev.id if ev else None,
                supporting_document_id=ev.document_id if ev else None,
                supporting_document_name=doc.original_filename if doc else None,
                supporting_page=ev.page_number if ev else None,
                extracted_evidence=ev.extracted_text if ev else None,
                verification_result=d.verification_result,
                decision=d.decision,
                reason=d.reason,
                recommended_action=d.recommended_action,
                validation_checks=d.validation_checks,
                unresolved_issues=d.unresolved_issues,
                is_synthetic_fixture=d.is_synthetic_fixture,
                user_review_note=d.user_review_note,
                is_current=d.is_current,
                created_at=d.created_at,
            )
        )
    return rows


@router.get(
    "/analyses/{analysis_id}/compliance",
    response_model=list[ComplianceMatrixRowResponse],
    summary="List current requirement-level compliance decisions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_compliance_decisions(
    analysis_id: uuid.UUID,
    decision: str | None = Query(default=None),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ComplianceMatrixRowResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    q = select(ComplianceDecision).where(
        ComplianceDecision.analysis_id == analysis.id,
        ComplianceDecision.is_current.is_(True),
    )
    if decision:
        q = q.where(ComplianceDecision.decision == decision)
    decs = (await db.execute(q.order_by(ComplianceDecision.created_at.asc()))).scalars().all()
    rows = await _build_matrix_rows(db, decs)
    if category:
        rows = [r for r in rows if r.category == category]
    if search:
        s = search.lower()
        rows = [
            r for r in rows
            if s in f"{r.requirement_name} {r.tender_condition or ''} {r.reason} {r.extracted_evidence or ''}".lower()
        ]
    return rows


@router.get(
    "/compliance/decisions/{decision_id}",
    response_model=ComplianceMatrixRowResponse,
    summary="Get a single compliance decision with full evidence provenance",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_compliance_decision(
    decision_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ComplianceMatrixRowResponse:
    dec = (
        await db.execute(select(ComplianceDecision).where(ComplianceDecision.id == decision_id))
    ).scalar_one_or_none()
    if dec is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compliance decision not found.",
            error_code="DECISION_NOT_FOUND",
        )
    await _get_owned_analysis(db, dec.analysis_id, current_user)
    rows = await _build_matrix_rows(db, [dec])
    return rows[0]


@router.post(
    "/compliance/decisions/{decision_id}/review",
    response_model=ComplianceMatrixRowResponse,
    summary="Submit manual review on a compliance decision while preserving original decision",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def review_compliance_decision(
    decision_id: uuid.UUID,
    payload: ComplianceReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ComplianceMatrixRowResponse:
    orig = (
        await db.execute(select(ComplianceDecision).where(ComplianceDecision.id == decision_id))
    ).scalar_one_or_none()
    if orig is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compliance decision not found.",
            error_code="DECISION_NOT_FOUND",
        )
    await _get_owned_analysis(db, orig.analysis_id, current_user)

    # Preserve original decision as historical and create a new current decision record
    orig.is_current = False
    updated = ComplianceDecision(
        analysis_id=orig.analysis_id,
        requirement_id=orig.requirement_id,
        supporting_evidence_id=orig.supporting_evidence_id,
        previous_decision_id=orig.id,
        decision=payload.decision or orig.decision,
        verification_result="MANUALLY_REVIEWED",
        reason=orig.reason,
        recommended_action=orig.recommended_action,
        validation_checks=list(orig.validation_checks) + ["manual_review:RECORDED"],
        unresolved_issues=[] if payload.decision == "ACCEPT" else list(orig.unresolved_issues),
        is_synthetic_fixture=orig.is_synthetic_fixture,
        user_review_note=payload.user_review_note,
        is_current=True,
    )
    db.add(updated)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=orig.analysis_id,
            event_type="COMPLIANCE_DECISION_REVIEWED",
            details={
                "previous_decision_id": str(orig.id),
                "previous_decision": orig.decision,
                "new_decision": updated.decision,
                "note": payload.user_review_note,
            },
        )
    )
    await db.flush()
    await db.refresh(updated)
    rows = await _build_matrix_rows(db, [updated])
    return rows[0]


@router.get(
    "/analyses/{analysis_id}/evidence",
    response_model=list[SupportingEvidenceResponse],
    summary="List all extracted bidder supporting evidence for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_supporting_evidence(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SupportingEvidenceResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(SupportingEvidence)
            .where(SupportingEvidence.analysis_id == analysis.id)
            .order_by(SupportingEvidence.created_at.asc())
        )
    ).scalars().all()
    return [SupportingEvidenceResponse.model_validate(r) for r in rows]


@router.get(
    "/evidence/{evidence_id}",
    response_model=SupportingEvidenceResponse,
    summary="Get a single supporting evidence record",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_supporting_evidence(
    evidence_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SupportingEvidenceResponse:
    ev = (
        await db.execute(select(SupportingEvidence).where(SupportingEvidence.id == evidence_id))
    ).scalar_one_or_none()
    if ev is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supporting evidence not found.",
            error_code="EVIDENCE_NOT_FOUND",
        )
    await _get_owned_analysis(db, ev.analysis_id, current_user)
    return SupportingEvidenceResponse.model_validate(ev)


@router.post(
    "/evidence/{evidence_id}/review",
    response_model=SupportingEvidenceResponse,
    summary="Flag supporting evidence for manual review without overwriting raw inference",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def review_supporting_evidence(
    evidence_id: uuid.UUID,
    payload: EvidenceReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SupportingEvidenceResponse:
    ev = (
        await db.execute(select(SupportingEvidence).where(SupportingEvidence.id == evidence_id))
    ).scalar_one_or_none()
    if ev is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supporting evidence not found.",
            error_code="EVIDENCE_NOT_FOUND",
        )
    await _get_owned_analysis(db, ev.analysis_id, current_user)
    ev.review_flag = payload.review_flag
    if payload.user_correction_note is not None:
        ev.user_correction_note = payload.user_correction_note
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=ev.analysis_id,
            event_type="EVIDENCE_REVIEW_FLAGGED",
            details={"evidence_id": str(ev.id), "note": payload.user_correction_note},
        )
    )
    await db.flush()
    await db.refresh(ev)
    return SupportingEvidenceResponse.model_validate(ev)

