"""ClauseDrift API endpoints: tender versions, clause comparisons, stale decisions, and precedence."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis
from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.clause_version import ClauseVersion
from app.models.compliance_decision import ComplianceDecision
from app.models.tender_clause import TenderClause
from app.models.tender_requirement import TenderRequirement
from app.models.tender_version import TenderVersion
from app.models.user import User
from app.schemas.clausedrift import (
    AffectedRequirementResponse,
    ClauseDiffResponse,
    CompareVersionsRequest,
    CreateTenderVersionRequest,
    ResolvePrecedenceRequest,
    TenderClauseResponse,
    TenderVersionResponse,
)
from app.services.clausedrift_service import (
    compare_tender_versions,
    create_tender_version,
    reevaluate_diff_decision,
)
from app.services.proofgraph_service import build_or_refresh_proofgraph

router = APIRouter(tags=["ClauseDrift"])


async def _get_owned_analysis(db: AsyncSession, analysis_id: uuid.UUID, user: User) -> Analysis:
    analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one_or_none()
    if analysis is None:
        raise AppHTTPException(status_code=404, detail="Analysis not found.", error_code="ANALYSIS_NOT_FOUND")
    if analysis.user_id != user.id:
        raise AppHTTPException(status_code=403, detail="Not authorized for this analysis.", error_code="FORBIDDEN")
    return analysis


@router.post(
    "/analyses/{analysis_id}/clausedrift/versions",
    response_model=TenderVersionResponse,
    status_code=201,
    summary="Register a tender version or corrigendum and extract clauses",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def create_version_endpoint(
    analysis_id: uuid.UUID,
    payload: CreateTenderVersionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TenderVersionResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    tv = await create_tender_version(
        db,
        analysis_id=analysis_id,
        user_id=current_user.id,
        document_id=payload.document_id,
        version_identifier=payload.version_identifier,
        version_type=payload.version_type,
        previous_version_id=payload.previous_version_id,
        supersession_note=payload.supersession_note,
        clauses_override=payload.clauses,
    )
    count = (
        await db.execute(select(func.count()).select_from(TenderClause).where(TenderClause.tender_version_id == tv.id))
    ).scalar_one()
    res = TenderVersionResponse.model_validate(tv)
    res.clause_count = count
    return res


@router.get(
    "/analyses/{analysis_id}/clausedrift/versions",
    response_model=list[TenderVersionResponse],
    summary="List chronological tender versions for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_versions_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TenderVersionResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(TenderVersion)
            .where(TenderVersion.analysis_id == analysis_id)
            .order_by(TenderVersion.created_at.asc())
        )
    ).scalars().all()
    out: list[TenderVersionResponse] = []
    for tv in rows:
        count = (
            await db.execute(
                select(func.count()).select_from(TenderClause).where(TenderClause.tender_version_id == tv.id)
            )
        ).scalar_one()
        item = TenderVersionResponse.model_validate(tv)
        item.clause_count = count
        out.append(item)
    return out


@router.get(
    "/clausedrift/versions/{version_id}/clauses",
    response_model=list[TenderClauseResponse],
    summary="List extracted clauses for a tender version",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_version_clauses_endpoint(
    version_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TenderClauseResponse]:
    tv = (await db.execute(select(TenderVersion).where(TenderVersion.id == version_id))).scalar_one_or_none()
    if tv is None:
        raise AppHTTPException(status_code=404, detail="Tender version not found.", error_code="VERSION_NOT_FOUND")
    await _get_owned_analysis(db, tv.analysis_id, current_user)
    clauses = (
        await db.execute(
            select(TenderClause)
            .where(TenderClause.tender_version_id == version_id)
            .order_by(TenderClause.source_page.asc())
        )
    ).scalars().all()
    return [TenderClauseResponse.model_validate(c) for c in clauses]


@router.post(
    "/analyses/{analysis_id}/clausedrift/compare",
    response_model=list[ClauseDiffResponse],
    summary="Compare two tender versions and flag stale compliance decisions",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def compare_versions_endpoint(
    analysis_id: uuid.UUID,
    payload: CompareVersionsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClauseDiffResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    diffs = await compare_tender_versions(
        db,
        analysis_id=analysis_id,
        user_id=current_user.id,
        base_version_id=payload.base_version_id,
        target_version_id=payload.target_version_id,
    )
    await build_or_refresh_proofgraph(db, analysis_id=analysis_id, user_id=current_user.id)
    return [ClauseDiffResponse.model_validate(d) for d in diffs]


@router.get(
    "/analyses/{analysis_id}/clausedrift/diffs",
    response_model=list[ClauseDiffResponse],
    summary="List clause differences with optional filters",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_diffs_endpoint(
    analysis_id: uuid.UUID,
    classification: str | None = Query(default=None),
    impacted_category: str | None = Query(default=None),
    review_status: str | None = Query(default=None),
    stale_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClauseDiffResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    q = select(ClauseDiff).where(ClauseDiff.analysis_id == analysis_id)
    if classification:
        q = q.where(ClauseDiff.change_classification == classification)
    if impacted_category:
        q = q.where(ClauseDiff.impacted_category == impacted_category)
    if review_status:
        q = q.where(ClauseDiff.review_status == review_status)
    if stale_only:
        q = q.where(ClauseDiff.stale_decision_flagged.is_(True))
    rows = (await db.execute(q.order_by(ClauseDiff.created_at.desc()))).scalars().all()
    return [ClauseDiffResponse.model_validate(r) for r in rows]


@router.get(
    "/analyses/{analysis_id}/clausedrift/affected-requirements",
    response_model=list[AffectedRequirementResponse],
    summary="List requirements and compliance decisions affected by clause drift",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_affected_requirements_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AffectedRequirementResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    diffs = (
        await db.execute(
            select(ClauseDiff).where(
                ClauseDiff.analysis_id == analysis_id,
                ClauseDiff.affected_requirement_id.is_not(None),
            )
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
    out: list[AffectedRequirementResponse] = []
    for d in diffs:
        req = reqs.get(d.affected_requirement_id)  # type: ignore[arg-type]
        if not req:
            continue
        dec = decs.get(d.affected_decision_id) if d.affected_decision_id else None
        prev_dec = decs.get(dec.previous_decision_id) if dec and dec.previous_decision_id else None
        out.append(
            AffectedRequirementResponse(
                diff_id=d.id,
                requirement_id=req.id,
                requirement_name=req.requirement_name,
                category=req.category,
                change_classification=d.change_classification,
                stale_decision_flagged=d.stale_decision_flagged,
                previous_decision=prev_dec.decision if prev_dec else (dec.decision if d.stale_decision_flagged and dec else None),
                current_decision=dec.decision if dec else None,
                review_status=d.review_status,
            )
        )
    return out


@router.get(
    "/clausedrift/requirements/{requirement_id}/history",
    summary="Retrieve clause version history for a requirement",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_requirement_clause_history(
    requirement_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    req = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.id == requirement_id))
    ).scalar_one_or_none()
    if req is None:
        raise AppHTTPException(status_code=404, detail="Requirement not found.", error_code="REQ_NOT_FOUND")
    await _get_owned_analysis(db, req.analysis_id, current_user)
    versions = (
        await db.execute(
            select(ClauseVersion)
            .where(ClauseVersion.requirement_id == requirement_id)
            .order_by(ClauseVersion.version_index.asc())
        )
    ).scalars().all()
    return [
        {
            "id": str(v.id),
            "version_index": v.version_index,
            "document_name": v.document_name,
            "page_number": v.page_number,
            "value": v.value,
            "clause_text": v.clause_text,
            "effective_status": v.effective_status,
            "is_superseded": v.is_superseded,
            "created_at": v.created_at.isoformat(),
        }
        for v in versions
    ]


@router.post(
    "/clausedrift/diffs/{diff_id}/reevaluate",
    response_model=ClauseDiffResponse,
    summary="Re-evaluate affected compliance decision and run reliability validation",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def reevaluate_diff_endpoint(
    diff_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClauseDiffResponse:
    diff = (await db.execute(select(ClauseDiff).where(ClauseDiff.id == diff_id))).scalar_one_or_none()
    if diff is None:
        raise AppHTTPException(status_code=404, detail="Clause diff not found.", error_code="DIFF_NOT_FOUND")
    await _get_owned_analysis(db, diff.analysis_id, current_user)
    updated = await reevaluate_diff_decision(db, diff_id=diff_id, user_id=current_user.id)
    await build_or_refresh_proofgraph(db, analysis_id=diff.analysis_id, user_id=current_user.id)
    return ClauseDiffResponse.model_validate(updated)


@router.post(
    "/clausedrift/diffs/{diff_id}/resolve-precedence",
    response_model=ClauseDiffResponse,
    summary="Resolve ambiguous amendment precedence with human reviewer note",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def resolve_precedence_endpoint(
    diff_id: uuid.UUID,
    payload: ResolvePrecedenceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClauseDiffResponse:
    diff = (await db.execute(select(ClauseDiff).where(ClauseDiff.id == diff_id))).scalar_one_or_none()
    if diff is None:
        raise AppHTTPException(status_code=404, detail="Clause diff not found.", error_code="DIFF_NOT_FOUND")
    await _get_owned_analysis(db, diff.analysis_id, current_user)
    diff.precedence_status = payload.precedence_status
    diff.review_status = "REVIEWED"
    diff.reviewer_note = payload.reviewer_note
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=diff.analysis_id,
            event_type="CLAUSEDRIFT_PRECEDENCE_RESOLVED",
            details={"diff_id": str(diff.id), "precedence_status": payload.precedence_status},
        )
    )
    await db.commit()
    await db.refresh(diff)
    return ClauseDiffResponse.model_validate(diff)
