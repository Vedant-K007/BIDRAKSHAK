"""Processing job status and retry endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.api.v1.endpoints.documents import get_job_session_factory
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis
from app.models.audit_event import AuditEvent
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.user import User
from app.schemas.document import ProcessingJobResponse
from app.services.document_processor import process_document_job

router = APIRouter(tags=["Processing Jobs"])


async def _get_owned_job(
    db: AsyncSession, job_id: uuid.UUID, user: User
) -> ProcessingJob:
    job = (await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))).scalar_one_or_none()
    if job is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Processing job not found.",
            error_code="JOB_NOT_FOUND",
        )
    analysis = (await db.execute(select(Analysis).where(Analysis.id == job.analysis_id))).scalar_one_or_none()
    if analysis is None or analysis.user_id != user.id:
        raise AppHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this processing job.",
            error_code="FORBIDDEN_JOB",
        )
    return job


@router.get(
    "/analyses/{analysis_id}/jobs",
    response_model=list[ProcessingJobResponse],
    summary="List all processing jobs for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_analysis_jobs(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProcessingJobResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(ProcessingJob)
            .where(ProcessingJob.analysis_id == analysis.id)
            .order_by(ProcessingJob.created_at.desc())
        )
    ).scalars().all()
    return [ProcessingJobResponse.model_validate(r) for r in rows]


@router.get(
    "/jobs/{job_id}",
    response_model=ProcessingJobResponse,
    summary="Get processing job status",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_job_status(
    job_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProcessingJobResponse:
    job = await _get_owned_job(db, job_id, current_user)
    return ProcessingJobResponse.model_validate(job)


@router.post(
    "/jobs/{job_id}/retry",
    response_model=ProcessingJobResponse,
    summary="Retry a failed processing job",
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
async def retry_job(
    job_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    job_factory=Depends(get_job_session_factory),
) -> ProcessingJobResponse:
    job = await _get_owned_job(db, job_id, current_user)
    if job.status != JobStatus.FAILED:
        raise AppHTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only FAILED jobs can be retried (current status: {job.status.value}).",
            error_code="JOB_NOT_RETRYABLE",
        )
    if job.document_id is None:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job has no associated document.",
            error_code="JOB_MISSING_DOCUMENT",
        )

    job.status = JobStatus.UPLOADED
    job.progress_pct = 0.05
    job.current_step = "Re-queued for processing"
    job.error_message = None
    job.finished_at = None
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=job.analysis_id,
            event_type="JOB_RETRIED",
            details={"job_id": str(job.id), "document_id": str(job.document_id)},
        )
    )
    await db.flush()
    await db.refresh(job)

    background_tasks.add_task(
        process_document_job,
        job_id=job.id,
        document_id=job.document_id,
        user_id=current_user.id,
        session_factory=job_factory,
    )
    return ProcessingJobResponse.model_validate(job)

