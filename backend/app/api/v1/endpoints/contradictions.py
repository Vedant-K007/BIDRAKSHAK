"""Contradiction Radar API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.contradiction import Contradiction
from app.models.user import User
from app.schemas.contradiction import (
    ContradictionResponse,
    ContradictionReviewRequest,
    ContradictionReviewResponse,
)
from app.services.contradiction_service import (
    detect_contradictions,
    list_contradictions,
    review_contradiction,
)

router = APIRouter(tags=["Contradiction Radar"])


@router.post(
    "/analyses/{analysis_id}/contradictions/detect",
    response_model=list[ContradictionResponse],
    summary="Detect cross-document contradictions while ignoring harmless formatting variations",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def detect_contradictions_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ContradictionResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await detect_contradictions(db, analysis_id=analysis_id, user_id=current_user.id)


@router.get(
    "/analyses/{analysis_id}/contradictions",
    response_model=list[ContradictionResponse],
    summary="List detected contradictions for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_contradictions_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ContradictionResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await list_contradictions(db, analysis_id=analysis_id)


@router.post(
    "/contradictions/{contradiction_id}/review",
    response_model=ContradictionReviewResponse,
    summary="Submit review note, resolve contradiction, and optionally request re-evaluation",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def review_contradiction_endpoint(
    contradiction_id: uuid.UUID,
    payload: ContradictionReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ContradictionReviewResponse:
    c = (await db.execute(select(Contradiction).where(Contradiction.id == contradiction_id))).scalar_one_or_none()
    if c is None:
        raise AppHTTPException(status_code=404, detail="Contradiction not found.", error_code="CONTRADICTION_NOT_FOUND")
    await _get_owned_analysis(db, c.analysis_id, current_user)
    return await review_contradiction(
        db,
        contradiction_id=contradiction_id,
        user_id=current_user.id,
        review_note=payload.review_note,
        resolution_status=payload.resolution_status,
        reevaluation_requested=payload.reevaluation_requested,
    )

