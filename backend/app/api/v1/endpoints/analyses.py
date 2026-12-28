"""Analysis CRUD endpoints with ownership enforcement and audit logging."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis, AnalysisStatus
from app.models.audit_event import AuditEvent
from app.models.user import User
from app.schemas.analysis import (
    AnalysisCreate,
    AnalysisListResponse,
    AnalysisResponse,
    AnalysisUpdate,
)

router = APIRouter(prefix="/analyses", tags=["Analyses"])


async def _get_owned_analysis(
    db: AsyncSession, analysis_id: uuid.UUID, user: User
) -> Analysis:
    res = await db.execute(select(Analysis).where(Analysis.id == analysis_id))
    analysis = res.scalar_one_or_none()
    if analysis is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found.",
            error_code="ANALYSIS_NOT_FOUND",
        )
    if analysis.user_id != user.id:
        raise AppHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this analysis.",
            error_code="FORBIDDEN_ANALYSIS",
        )
    return analysis


@router.post(
    "",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new tender analysis",
    responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
async def create_analysis(
    payload: AnalysisCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisResponse:
    analysis = Analysis(
        user_id=current_user.id,
        business_profile_id=payload.business_profile_id,
        name=payload.name.strip(),
        tender_reference=payload.tender_reference,
        procuring_department=payload.procuring_department,
        notes=payload.notes,
        status=AnalysisStatus.DRAFT,
    )
    db.add(analysis)
    await db.flush()
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="ANALYSIS_CREATED",
            details={"name": analysis.name, "tender_reference": analysis.tender_reference},
        )
    )
    await db.flush()
    await db.refresh(analysis)
    return AnalysisResponse.model_validate(analysis)


@router.get(
    "",
    response_model=AnalysisListResponse,
    summary="List analyses owned by the authenticated user with pagination and status filter",
    responses={401: {"model": ErrorResponse}},
)
async def list_analyses(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    status_filter: AnalysisStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisListResponse:
    base_q = select(Analysis).where(Analysis.user_id == current_user.id)
    count_q = select(func.count()).select_from(Analysis).where(Analysis.user_id == current_user.id)
    if status_filter is not None:
        base_q = base_q.where(Analysis.status == status_filter)
        count_q = count_q.where(Analysis.status == status_filter)

    total = int((await db.execute(count_q)).scalar_one())
    rows = (
        await db.execute(
            base_q.order_by(Analysis.created_at.desc()).offset(skip).limit(limit)
        )
    ).scalars().all()
    return AnalysisListResponse(
        items=[AnalysisResponse.model_validate(r) for r in rows],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{analysis_id}",
    response_model=AnalysisResponse,
    summary="Get a single analysis by ID",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    return AnalysisResponse.model_validate(analysis)


@router.patch(
    "/{analysis_id}",
    response_model=AnalysisResponse,
    summary="Update analysis metadata",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_analysis(
    analysis_id: uuid.UUID,
    payload: AnalysisUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(analysis, k, v)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="ANALYSIS_UPDATED",
            details=payload.model_dump(exclude_unset=True, mode="json"),
        )
    )
    await db.flush()
    await db.refresh(analysis)
    return AnalysisResponse.model_validate(analysis)


@router.delete(
    "/{analysis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Delete an analysis (retains AuditEvent history)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def delete_analysis(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="ANALYSIS_DELETED",
            details={"deleted_analysis_id": str(analysis.id), "name": analysis.name},
        )
    )
    await db.flush()
    await db.delete(analysis)
    await db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
