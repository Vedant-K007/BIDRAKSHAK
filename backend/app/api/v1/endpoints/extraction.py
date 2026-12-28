"""Patram 1.5 tender requirement extraction, raw output, and review endpoints."""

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
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.inference_output import RawInferenceOutput
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.tender_requirement import TenderRequirement
from app.models.user import User
from app.schemas.document import ProcessingJobResponse
from app.schemas.extraction import (
    ExtractionStartRequest,
    ExtractionStatsResponse,
    RawInferenceResponse,
    RequirementReviewRequest,
    TenderRequirementResponse,
)
from app.services.extraction_service import run_extraction_job

router = APIRouter(tags=["Patram Extraction"])


@router.post(
    "/analyses/{analysis_id}/process",
    response_model=ProcessingJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start Patram 1.5 tender requirement extraction on rendered tender pages",
    responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def start_extraction(
    analysis_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: ExtractionStartRequest = ExtractionStartRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    job_factory=Depends(get_job_session_factory),
) -> ProcessingJobResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    tender_docs = (
        await db.execute(
            select(Document).where(
                Document.analysis_id == analysis.id,
                Document.doc_role == DocumentRole.TENDER,
            )
        )
    ).scalars().all()
    if not tender_docs:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload at least one TENDER PDF before starting extraction.",
            error_code="NO_TENDER_DOCUMENT",
        )

    job = ProcessingJob(
        analysis_id=analysis.id,
        status=JobStatus.UPLOADED,
        progress_pct=0.05,
        current_step="Queued for Patram 1.5 extraction",
    )
    db.add(job)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="EXTRACTION_STARTED",
            details={"use_synthetic_fixture": payload.use_synthetic_fixture},
        )
    )
    await db.flush()
    await db.refresh(job)

    background_tasks.add_task(
        run_extraction_job,
        job_id=job.id,
        analysis_id=analysis.id,
        user_id=current_user.id,
        use_synthetic_fixture=payload.use_synthetic_fixture,
        retry_failed_only=False,
        session_factory=job_factory,
    )
    return ProcessingJobResponse.model_validate(job)


@router.post(
    "/analyses/{analysis_id}/extraction/retry-failed",
    response_model=ProcessingJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Retry extraction only for pages whose previous inference failed",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def retry_failed_pages(
    analysis_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    payload: ExtractionStartRequest = ExtractionStartRequest(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    job_factory=Depends(get_job_session_factory),
) -> ProcessingJobResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    job = ProcessingJob(
        analysis_id=analysis.id,
        status=JobStatus.UPLOADED,
        progress_pct=0.05,
        current_step="Retrying failed page inferences",
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)

    background_tasks.add_task(
        run_extraction_job,
        job_id=job.id,
        analysis_id=analysis.id,
        user_id=current_user.id,
        use_synthetic_fixture=payload.use_synthetic_fixture,
        retry_failed_only=True,
        session_factory=job_factory,
    )
    return ProcessingJobResponse.model_validate(job)


@router.get(
    "/analyses/{analysis_id}/requirements",
    response_model=list[TenderRequirementResponse],
    summary="List extracted tender requirements for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_requirements(
    analysis_id: uuid.UUID,
    category: str | None = Query(default=None),
    extraction_status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TenderRequirementResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    q = select(TenderRequirement).where(TenderRequirement.analysis_id == analysis.id)
    if category:
        q = q.where(TenderRequirement.category == category)
    if extraction_status:
        q = q.where(TenderRequirement.extraction_status == extraction_status)
    rows = (await db.execute(q.order_by(TenderRequirement.category.asc(), TenderRequirement.requirement_key.asc()))).scalars().all()
    if search:
        s = search.lower()
        rows = [
            r for r in rows
            if s in f"{r.requirement_name} {r.extracted_value or ''} {r.source_text or ''}".lower()
        ]
    return [TenderRequirementResponse.model_validate(r) for r in rows]


async def _get_owned_requirement(
    db: AsyncSession, requirement_id: uuid.UUID, user: User
) -> TenderRequirement:
    req = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.id == requirement_id))
    ).scalar_one_or_none()
    if req is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tender requirement not found.",
            error_code="REQUIREMENT_NOT_FOUND",
        )
    analysis = (await db.execute(select(Analysis).where(Analysis.id == req.analysis_id))).scalar_one_or_none()
    if analysis is None or analysis.user_id != user.id:
        raise AppHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this requirement.",
            error_code="FORBIDDEN_REQUIREMENT",
        )
    return req


@router.get(
    "/requirements/{requirement_id}",
    response_model=TenderRequirementResponse,
    summary="Get a single extracted requirement with source provenance",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_requirement(
    requirement_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TenderRequirementResponse:
    req = await _get_owned_requirement(db, requirement_id, current_user)
    return TenderRequirementResponse.model_validate(req)


@router.post(
    "/requirements/{requirement_id}/review",
    response_model=TenderRequirementResponse,
    summary="Flag an extracted requirement for manual review without overwriting raw inference",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def review_requirement(
    requirement_id: uuid.UUID,
    payload: RequirementReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TenderRequirementResponse:
    req = await _get_owned_requirement(db, requirement_id, current_user)
    req.review_flag = payload.review_flag
    if payload.review_flag:
        req.extraction_status = "NEEDS_REVIEW"
        req.validation_status = "FLAGGED_BY_USER"
    if payload.user_correction_note is not None:
        req.user_correction_note = payload.user_correction_note

    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=req.analysis_id,
            event_type="REQUIREMENT_REVIEW_FLAGGED",
            requirement_key=req.requirement_key,
            details={
                "requirement_id": str(req.id),
                "review_flag": payload.review_flag,
                "user_correction_note": payload.user_correction_note,
            },
        )
    )
    await db.flush()
    await db.refresh(req)
    return TenderRequirementResponse.model_validate(req)


@router.get(
    "/analyses/{analysis_id}/raw-outputs",
    response_model=list[RawInferenceResponse],
    summary="List raw unmodified Patram inference outputs for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_raw_outputs(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RawInferenceResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(RawInferenceOutput)
            .join(DocumentPage, RawInferenceOutput.document_page_id == DocumentPage.id)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis.id)
            .order_by(DocumentPage.page_number.asc(), RawInferenceOutput.created_at.desc())
        )
    ).scalars().all()
    return [RawInferenceResponse.model_validate(r) for r in rows]


@router.get(
    "/analyses/{analysis_id}/extraction/stats",
    response_model=ExtractionStatsResponse,
    summary="Get extraction statistics for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def extraction_stats(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExtractionStatsResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    pages = (
        await db.execute(
            select(DocumentPage)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis.id, Document.doc_role == DocumentRole.TENDER)
        )
    ).scalars().all()
    raws = (
        await db.execute(
            select(RawInferenceOutput)
            .join(DocumentPage, RawInferenceOutput.document_page_id == DocumentPage.id)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis.id)
        )
    ).scalars().all()
    reqs = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis.id))
    ).scalars().all()

    by_status: dict[str, int] = {}
    by_cat: dict[str, int] = {}
    for r in reqs:
        by_status[r.extraction_status] = by_status.get(r.extraction_status, 0) + 1
        by_cat[r.category] = by_cat.get(r.category, 0) + 1

    latest_by_page: dict[uuid.UUID, RawInferenceOutput] = {}
    for rw in raws:
        if rw.document_page_id not in latest_by_page or rw.created_at > latest_by_page[rw.document_page_id].created_at:
            latest_by_page[rw.document_page_id] = rw

    return ExtractionStatsResponse(
        analysis_id=analysis.id,
        is_synthetic_fixture=analysis.is_synthetic_fixture,
        total_pages=len(pages),
        pages_succeeded=sum(1 for rw in latest_by_page.values() if rw.status == "success"),
        pages_failed=sum(1 for rw in latest_by_page.values() if rw.status != "success"),
        total_requirements=len(reqs),
        counts_by_status=by_status,
        counts_by_category=by_cat,
    )

