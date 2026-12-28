"""Knockout-First Screening API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.knockout_finding import KnockoutFinding
from app.models.user import User
from app.schemas.knockout import (
    KnockoutFindingResponse,
    KnockoutReadinessResponse,
    UpdateKnockoutActionRequest,
)
from app.services.knockout_service import run_knockout_screening, update_knockout_action

router = APIRouter(tags=["Knockout Screening"])


@router.post(
    "/analyses/{analysis_id}/knockout/screen",
    response_model=KnockoutReadinessResponse,
    summary="Run Knockout-First screening and generate prioritized disqualifiers",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def run_knockout_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> KnockoutReadinessResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await run_knockout_screening(db, analysis_id=analysis_id, user_id=current_user.id)


@router.get(
    "/analyses/{analysis_id}/knockout/readiness",
    response_model=KnockoutReadinessResponse,
    summary="Retrieve current Knockout-First readiness overview and findings",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_knockout_readiness_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> KnockoutReadinessResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await run_knockout_screening(db, analysis_id=analysis_id, user_id=current_user.id)


@router.patch(
    "/knockout/findings/{finding_id}/action",
    response_model=KnockoutFindingResponse,
    summary="Update knockout action status (PENDING, IN_PROGRESS, RESOLVED)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_knockout_action_endpoint(
    finding_id: uuid.UUID,
    payload: UpdateKnockoutActionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> KnockoutFindingResponse:
    kf = (await db.execute(select(KnockoutFinding).where(KnockoutFinding.id == finding_id))).scalar_one_or_none()
    if kf is None:
        raise AppHTTPException(status_code=404, detail="Knockout finding not found.", error_code="KNOCKOUT_NOT_FOUND")
    await _get_owned_analysis(db, kf.analysis_id, current_user)
    return await update_knockout_action(
        db,
        finding_id=finding_id,
        user_id=current_user.id,
        action_status=payload.action_status,
    )

