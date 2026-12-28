"""Reporting & Export Engine API endpoints."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Response
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.audit_event import AuditEvent
from app.models.generated_report import GeneratedReport
from app.models.user import User
from app.schemas.reports import (
    GeneratedReportResponse,
    GenerateReportRequest,
    ReportStatusResponse,
)
from app.services.report_service import export_csv_bytes, generate_report

router = APIRouter(tags=["Reports & Exports"])


async def _get_owned_report(db: AsyncSession, report_id: uuid.UUID, user: User) -> GeneratedReport:
    rep = (await db.execute(select(GeneratedReport).where(GeneratedReport.id == report_id))).scalar_one_or_none()
    if rep is None:
        raise AppHTTPException(status_code=404, detail="Report not found.", error_code="REPORT_NOT_FOUND")
    await _get_owned_analysis(db, rep.analysis_id, user)
    return rep


@router.post(
    "/analyses/{analysis_id}/reports/generate",
    response_model=GeneratedReportResponse,
    status_code=201,
    summary="Generate a versioned, snapshot-backed compliance report (PDF, JSON, or MARKDOWN)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def generate_report_endpoint(
    analysis_id: uuid.UUID,
    payload: GenerateReportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GeneratedReportResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    rep = await generate_report(
        db,
        analysis_id=analysis_id,
        user_id=current_user.id,
        report_format=payload.report_format,
        report_type=payload.report_type,
    )
    return GeneratedReportResponse.model_validate(rep)


@router.get(
    "/analyses/{analysis_id}/reports",
    response_model=list[GeneratedReportResponse],
    summary="List all generated report versions for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_reports_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[GeneratedReportResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(GeneratedReport)
            .where(GeneratedReport.analysis_id == analysis_id)
            .order_by(GeneratedReport.report_version.desc())
        )
    ).scalars().all()
    return [GeneratedReportResponse.model_validate(r) for r in rows]


@router.get(
    "/reports/{report_id}",
    response_model=GeneratedReportResponse,
    summary="Get report metadata and immutable snapshot",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_report_endpoint(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> GeneratedReportResponse:
    rep = await _get_owned_report(db, report_id, current_user)
    return GeneratedReportResponse.model_validate(rep)


@router.get(
    "/reports/{report_id}/status",
    response_model=ReportStatusResponse,
    summary="Get report generation status",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_report_status_endpoint(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ReportStatusResponse:
    rep = await _get_owned_report(db, report_id, current_user)
    return ReportStatusResponse(
        id=rep.id,
        generation_status=rep.generation_status,
        report_version=rep.report_version,
        report_format=rep.report_format,
        error_detail=rep.error_detail,
    )


@router.get(
    "/reports/{report_id}/download",
    summary="Authenticated download of generated report file",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def download_report_endpoint(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rep = await _get_owned_report(db, report_id, current_user)
    path = Path(rep.storage_path)
    if not path.exists():
        raise AppHTTPException(status_code=404, detail="Report file missing from storage.", error_code="REPORT_FILE_MISSING")

    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=rep.analysis_id,
            event_type="REPORT_DOWNLOADED",
            details={"report_id": str(rep.id), "version": rep.report_version},
        )
    )
    await db.commit()

    media = "application/pdf" if rep.report_format == "PDF" else ("application/json" if rep.report_format == "JSON" else "text/markdown")
    ext = "pdf" if rep.report_format == "PDF" else ("json" if rep.report_format == "JSON" else "md")
    return FileResponse(
        path=str(path),
        media_type=media,
        filename=f"bidrakshak_report_v{rep.report_version}.{ext}",
    )


@router.get("/analyses/{analysis_id}/exports/compliance.csv")
async def export_compliance_csv(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await _get_owned_analysis(db, analysis_id, current_user)
    data = await export_csv_bytes(db, analysis_id=analysis_id, kind="compliance")
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="compliance_matrix.csv"'},
    )


@router.get("/analyses/{analysis_id}/exports/findings.csv")
async def export_findings_csv(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await _get_owned_analysis(db, analysis_id, current_user)
    data = await export_csv_bytes(db, analysis_id=analysis_id, kind="findings")
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="knockout_findings.csv"'},
    )


@router.get("/analyses/{analysis_id}/exports/pre-bid-queries.csv")
async def export_queries_csv(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await _get_owned_analysis(db, analysis_id, current_user)
    data = await export_csv_bytes(db, analysis_id=analysis_id, kind="queries")
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="pre_bid_queries.csv"'},
    )

