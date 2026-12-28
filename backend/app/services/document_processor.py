"""Persistent PyMuPDF + OpenCV document ingestion and page rendering pipeline."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import fitz
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import logger
from app.database.session import get_session_factory
from app.models.audit_event import AuditEvent
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.processing_job import JobStatus, ProcessingJob
from risk_intelligence.quality_and_injection import DocumentQualityAnalyzer


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


async def process_document_job(
    *,
    job_id: uuid.UUID,
    document_id: uuid.UUID,
    user_id: uuid.UUID,
    session_factory=None,
) -> None:
    """Execute PyMuPDF metadata extraction, page rendering, and OpenCV quality checks."""
    factory = session_factory or get_session_factory()
    settings = get_settings()
    dpi = settings.render_dpi
    analyzer = DocumentQualityAnalyzer()

    async with factory() as db:
        job = (await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))).scalar_one_or_none()
        doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
        if job is None or doc is None:
            return

        async def _update_stage(status_val: JobStatus, step: str, pct: float) -> None:
            job.status = status_val
            job.current_step = step
            job.progress_pct = pct
            doc.processing_status = status_val.value
            await db.commit()

        try:
            job.started_at = _utc_now()
            job.error_message = None
            await _update_stage(JobStatus.VALIDATING, "Validating stored PDF", 0.15)

            abs_pdf = settings.storage_path / doc.storage_path
            if not abs_pdf.exists():
                raise FileNotFoundError("Stored PDF file is missing.")

            with fitz.open(abs_pdf) as pdf:
                if pdf.is_encrypted:
                    raise ValueError("Encrypted PDF cannot be processed.")
                total_pages = len(pdf)
                if total_pages == 0:
                    raise ValueError("PDF contains 0 pages.")

                await _update_stage(JobStatus.EXTRACTING_METADATA, "Extracting PDF metadata", 0.30)
                raw_meta = pdf.metadata or {}
                doc.pdf_metadata = {
                    k: str(v) for k, v in raw_meta.items() if v is not None and str(v).strip()
                }
                doc.page_count = total_pages
                await db.commit()

                # Clean any partial pages from an earlier failed attempt
                await db.execute(delete(DocumentPage).where(DocumentPage.document_id == doc.id))
                await db.commit()

                await _update_stage(JobStatus.PROCESSING_PAGES, "Extracting page layers", 0.50)

                pages_rel_dir = Path("page_images") / str(user_id) / str(doc.analysis_id) / str(doc.id)
                pages_abs_dir = settings.storage_path / pages_rel_dir
                pages_abs_dir.mkdir(parents=True, exist_ok=True)

                zoom = dpi / 72.0
                matrix = fitz.Matrix(zoom, zoom)

                await _update_stage(JobStatus.RENDERING_PAGES, "Rendering page images", 0.70)
                for idx in range(total_pages):
                    pno = idx + 1
                    page = pdf[idx]
                    rect = page.rect
                    text_layer = page.get_text("text") or ""

                    pix = page.get_pixmap(matrix=matrix, alpha=False)
                    rel_img = pages_rel_dir / f"page_{pno}.png"
                    abs_img = settings.storage_path / rel_img
                    pix.save(str(abs_img))

                    qr = analyzer.analyze_page(
                        abs_img,
                        document_name=doc.original_filename,
                        page_number=pno,
                        extracted_text=text_layer,
                    )

                    db.add(
                        DocumentPage(
                            document_id=doc.id,
                            page_number=pno,
                            image_path=str(rel_img).replace("\\", "/"),
                            width_px=pix.width,
                            height_px=pix.height,
                            width_pt=float(rect.width),
                            height_pt=float(rect.height),
                            dpi=dpi,
                            text_layer=text_layer,
                            is_readable=qr.is_readable,
                            quality_warnings=qr.quality_warnings,
                            injection_warnings=qr.injection_warnings,
                        )
                    )

                job.status = JobStatus.COMPLETED
                job.current_step = f"Completed ({total_pages} pages rendered at {dpi} DPI)"
                job.progress_pct = 1.0
                job.finished_at = _utc_now()
                doc.processing_status = JobStatus.COMPLETED.value
                db.add(
                    AuditEvent(
                        user_id=user_id,
                        analysis_id=doc.analysis_id,
                        event_type="DOCUMENT_PROCESSED",
                        details={"document_id": str(doc.id), "page_count": total_pages, "dpi": dpi},
                    )
                )
                await db.commit()
        except Exception as exc:
            logger.warning("Document processing failed for doc=%s: %s", doc.id, type(exc).__name__)
            await db.rollback()
            job = (await db.execute(select(ProcessingJob).where(ProcessingJob.id == job_id))).scalar_one_or_none()
            doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
            if job is not None and doc is not None:
                job.status = JobStatus.FAILED
                job.current_step = "Failed"
                job.error_message = f"{type(exc).__name__}: {exc}"
                job.finished_at = _utc_now()
                doc.processing_status = JobStatus.FAILED.value
                await db.commit()

