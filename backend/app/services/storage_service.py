"""Secure document upload validation and controlled user/analysis/document storage."""

from __future__ import annotations

import hashlib
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

import fitz
from fastapi import status

from app.core.config import get_settings
from app.core.exceptions import AppHTTPException

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(raw_name: str) -> str:
    """Validate against path traversal and return a safe filename."""
    if not raw_name or ".." in raw_name or "/" in raw_name or "\\" in raw_name or ":" in raw_name:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsafe filename: path traversal or directory separators are not permitted.",
            error_code="UNSAFE_FILENAME",
        )
    cleaned = _SAFE_NAME_RE.sub("_", raw_name.strip())
    if not cleaned:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must not be empty.",
            error_code="INVALID_FILENAME",
        )
    return cleaned


def validate_and_store_pdf(
    *,
    filename: str,
    content_type: str | None,
    data: bytes,
    user_id: uuid.UUID,
    analysis_id: uuid.UUID,
    document_id: uuid.UUID | None = None,
) -> tuple[uuid.UUID, str, str, int, str, int, dict[str, Any]]:
    """Validate PDF type, MIME, size, encryption, and structure; save under user/analysis/doc UUID.

    Returns (doc_id, safe_filename, relative_storage_path, size_bytes, sha256_hex, page_count, pdf_metadata).
    """
    settings = get_settings()
    safe_name = sanitize_filename(filename)

    if not safe_name.lower().endswith(".pdf"):
        raise AppHTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF files (.pdf) are supported.",
            error_code="UNSUPPORTED_MEDIA_TYPE",
        )

    if content_type and content_type.lower() not in ("application/pdf", "application/octet-stream"):
        raise AppHTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported MIME type '{content_type}'. Expected application/pdf.",
            error_code="UNSUPPORTED_MIME_TYPE",
        )

    if not data:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
            error_code="EMPTY_FILE",
        )

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise AppHTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Uploaded file exceeds maximum allowed size of {settings.max_upload_size_mb} MB.",
            error_code="FILE_TOO_LARGE",
        )

    if not data.startswith(b"%PDF-"):
        raise AppHTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File content does not match PDF signature.",
            error_code="INVALID_PDF_SIGNATURE",
        )

    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.is_encrypted:
                raise AppHTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Encrypted or password-protected PDFs are not supported.",
                    error_code="ENCRYPTED_PDF",
                )
            page_count = len(doc)
            if page_count == 0:
                raise AppHTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded PDF has 0 pages.",
                    error_code="EMPTY_PDF",
                )
            raw_meta = doc.metadata or {}
            pdf_metadata = {
                k: str(v) for k, v in raw_meta.items() if v is not None and str(v).strip()
            }
    except AppHTTPException:
        raise
    except Exception as exc:
        raise AppHTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Malformed or unreadable PDF: {type(exc).__name__}.",
            error_code="MALFORMED_PDF",
        ) from exc

    doc_uuid = document_id or uuid.uuid4()
    sha256_hex = hashlib.sha256(data).hexdigest()
    rel_path = Path("uploads") / str(user_id) / str(analysis_id) / str(doc_uuid) / "original.pdf"
    abs_path = settings.storage_path / rel_path
    abs_path.parent.mkdir(parents=True, exist_ok=True)
    abs_path.write_bytes(data)

    return (
        doc_uuid,
        safe_name,
        str(rel_path).replace("\\", "/"),
        len(data),
        sha256_hex,
        page_count,
        pdf_metadata,
    )


def delete_document_storage(
    *,
    storage_path: str,
    user_id: uuid.UUID,
    analysis_id: uuid.UUID,
    document_id: uuid.UUID,
) -> None:
    """Safely remove stored PDF and rendered page images for a document."""
    settings = get_settings()
    abs_pdf = settings.storage_path / storage_path
    if abs_pdf.exists():
        abs_pdf.unlink(missing_ok=True)
    if abs_pdf.parent.exists() and abs_pdf.parent.name == str(document_id):
        shutil.rmtree(abs_pdf.parent, ignore_errors=True)

    pages_dir = settings.storage_path / "page_images" / str(user_id) / str(analysis_id) / str(document_id)
    if pages_dir.exists():
        shutil.rmtree(pages_dir, ignore_errors=True)
