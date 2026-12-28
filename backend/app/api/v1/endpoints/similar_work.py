"""Similar-Work Solver API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import ErrorResponse
from app.database.session import get_db
from app.models.experience_project import ExperienceProject
from app.models.user import User
from app.schemas.similar_work import (
    ExperienceProjectResponse,
    ExtractProjectsRequest,
    SimilarWorkSummaryResponse,
)
from app.services.similar_work_service import evaluate_experience, extract_experience_projects

router = APIRouter(tags=["Similar-Work Solver"])


@router.post(
    "/analyses/{analysis_id}/similar-work/extract",
    response_model=list[ExperienceProjectResponse],
    summary="Extract experience projects from uploaded certificates or structured inputs",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def extract_projects_endpoint(
    analysis_id: uuid.UUID,
    payload: ExtractProjectsRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ExperienceProjectResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = await extract_experience_projects(
        db,
        analysis_id=analysis_id,
        user_id=current_user.id,
        projects_override=payload.projects if payload else None,
    )
    return [ExperienceProjectResponse.model_validate(r) for r in rows]


@router.get(
    "/analyses/{analysis_id}/similar-work/projects",
    response_model=list[ExperienceProjectResponse],
    summary="List extracted experience projects for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_projects_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ExperienceProjectResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(select(ExperienceProject).where(ExperienceProject.analysis_id == analysis_id))
    ).scalars().all()
    return [ExperienceProjectResponse.model_validate(r) for r in rows]


@router.post(
    "/analyses/{analysis_id}/similar-work/evaluate",
    response_model=SimilarWorkSummaryResponse,
    summary="Evaluate extracted experience projects against tender-specific requirements",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def evaluate_similar_work_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SimilarWorkSummaryResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await evaluate_experience(db, analysis_id=analysis_id, user_id=current_user.id)

