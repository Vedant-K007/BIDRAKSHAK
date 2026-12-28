"""Document upload, metadata, page rendering retrieval, and deletion endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.config import get_settings
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db, get_session_factory
from app.models.analysis import Analysis
from app.models.audit_event import AuditEvent
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.user import User
from app.schemas.document import DocumentPageResponse, DocumentResponse
from app.services.document_processor import process_document_job
from app.services.storage_service import delete_document_storage, validate_and_store_pdf

router = APIRouter(tags=["Documents"])


def get_job_session_factory():
    """Overridable dependency for background job DB session factory."""
    return get_session_factory()


@router.post(
    "/analyses/{analysis_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a validated PDF document and start background page processing",
    responses={
        400: {"model": ErrorResponse},
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
    },
)
async def upload_document(
    analysis_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    doc_role: DocumentRole = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    job_factory=Depends(get_job_session_factory),
) -> DocumentResponse:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    raw_bytes = await file.read()
    doc_id, safe_name, rel_path, size_bytes, sha256_hex, page_count, pdf_meta = validate_and_store_pdf(
        filename=file.filename or "",
        content_type=file.content_type,
        data=raw_bytes,
        user_id=current_user.id,
        analysis_id=analysis.id,
    )

    dup = await db.execute(
        select(Document).where(
            Document.analysis_id == analysis.id,
            Document.sha256 == sha256_hex,
        )
    )
    if dup.scalar_one_or_none() is not None:
        delete_document_storage(
            storage_path=rel_path,
            user_id=current_user.id,
            analysis_id=analysis.id,
            document_id=doc_id,
        )
        raise AppHTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document: '{safe_name}' has already been uploaded to this analysis.",
            error_code="DUPLICATE_DOCUMENT",
        )

    doc = Document(
        id=doc_id,
        analysis_id=analysis.id,
        doc_role=doc_role,
        original_filename=safe_name,
        storage_path=rel_path,
        mime_type="application/pdf",
        file_size_bytes=size_bytes,
        sha256=sha256_hex,
        page_count=page_count,
        processing_status=JobStatus.UPLOADED.value,
        pdf_metadata=pdf_meta,
    )
    db.add(doc)
    await db.flush()

    job = ProcessingJob(
        analysis_id=analysis.id,
        document_id=doc.id,
        status=JobStatus.UPLOADED,
        progress_pct=0.05,
        current_step="Queued for PDF processing",
    )
    db.add(job)
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=analysis.id,
            event_type="DOCUMENT_UPLOADED",
            details={"document_id": str(doc.id), "filename": safe_name, "role": doc_role.value},
        )
    )
    await db.flush()
    await db.refresh(doc)
    await db.refresh(job)

    background_tasks.add_task(
        process_document_job,
        job_id=job.id,
        document_id=doc.id,
        user_id=current_user.id,
        session_factory=job_factory,
    )

    resp = DocumentResponse.model_validate(doc)
    resp.latest_job_id = job.id
    return resp


@router.get(
    "/analyses/{analysis_id}/documents",
    response_model=list[DocumentResponse],
    summary="List all documents attached to an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_analysis_documents(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    analysis = await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(Document)
            .where(Document.analysis_id == analysis.id)
            .order_by(Document.created_at.asc())
        )
    ).scalars().all()
    jobs = (
        await db.execute(
            select(ProcessingJob)
            .where(ProcessingJob.analysis_id == analysis.id)
            .order_by(ProcessingJob.created_at.desc())
        )
    ).scalars().all()
    latest_job_by_doc: dict[uuid.UUID, uuid.UUID] = {}
    for j in jobs:
        if j.document_id and j.document_id not in latest_job_by_doc:
            latest_job_by_doc[j.document_id] = j.id

    out: list[DocumentResponse] = []
    for r in rows:
        item = DocumentResponse.model_validate(r)
        item.latest_job_id = latest_job_by_doc.get(r.id)
        out.append(item)
    return out


async def _get_owned_document(
    db: AsyncSession, document_id: uuid.UUID, user: User
) -> Document:
    res = await db.execute(select(Document).where(Document.id == document_id))
    doc = res.scalar_one_or_none()
    if doc is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
            error_code="DOCUMENT_NOT_FOUND",
        )
    analysis_res = await db.execute(select(Analysis).where(Analysis.id == doc.analysis_id))
    analysis = analysis_res.scalar_one_or_none()
    if analysis is None or analysis.user_id != user.id:
        raise AppHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this document.",
            error_code="FORBIDDEN_DOCUMENT",
        )
    return doc


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    summary="Get document metadata by ID",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    doc = await _get_owned_document(db, document_id, current_user)
    return DocumentResponse.model_validate(doc)


@router.get(
    "/documents/{document_id}/download",
    summary="Securely download the original uploaded PDF",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def download_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    doc = await _get_owned_document(db, document_id, current_user)
    abs_path = get_settings().storage_path / doc.storage_path
    if not abs_path.exists():
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored document file not found.",
            error_code="FILE_NOT_FOUND",
        )
    return FileResponse(
        path=str(abs_path),
        media_type="application/pdf",
        filename=doc.original_filename,
    )


@router.get(
    "/documents/{document_id}/pages",
    response_model=list[DocumentPageResponse],
    summary="List extracted page metadata for a document",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_document_pages(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentPageResponse]:
    doc = await _get_owned_document(db, document_id, current_user)
    pages = (
        await db.execute(
            select(DocumentPage)
            .where(DocumentPage.document_id == doc.id)
            .order_by(DocumentPage.page_number.asc())
        )
    ).scalars().all()
    return [DocumentPageResponse.model_validate(p) for p in pages]


@router.get(
    "/documents/{document_id}/pages/{page_number}",
    summary="Stream the rendered PNG image for a specific page",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_document_page_image(
    document_id: uuid.UUID,
    page_number: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    doc = await _get_owned_document(db, document_id, current_user)
    page = (
        await db.execute(
            select(DocumentPage).where(
                DocumentPage.document_id == doc.id,
                DocumentPage.page_number == page_number,
            )
        )
    ).scalar_one_or_none()
    if page is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rendered page {page_number} not found.",
            error_code="PAGE_NOT_FOUND",
        )
    abs_img = get_settings().storage_path / page.image_path
    if not abs_img.exists():
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rendered page image file not found.",
            error_code="PAGE_IMAGE_MISSING",
        )
    return FileResponse(path=str(abs_img), media_type="image/png")


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Delete a document and its stored files",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    doc = await _get_owned_document(db, document_id, current_user)
    delete_document_storage(
        storage_path=doc.storage_path,
        user_id=current_user.id,
        analysis_id=doc.analysis_id,
        document_id=doc.id,
    )
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=doc.analysis_id,
            event_type="DOCUMENT_DELETED",
            details={"document_id": str(doc.id), "filename": doc.original_filename},
        )
    )
    await db.delete(doc)
    await db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
