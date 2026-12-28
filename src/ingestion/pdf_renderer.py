"""Render PDF pages to PNG images using PyMuPDF (fitz)."""

from __future__ import annotations

from pathlib import Path

import fitz
from pydantic import BaseModel, Field


class PDFRenderError(RuntimeError):
    """Raised when a PDF cannot be opened or a requested page cannot be rendered."""


class RenderedPage(BaseModel):
    """Metadata for a rendered PDF page image."""

    document_name: str
    pdf_path: str
    page_number: int = Field(ge=1)
    total_pages: int = Field(ge=1)
    dpi: int = Field(ge=72, le=600)
    image_path: str
    width: int = Field(ge=1)
    height: int = Field(ge=1)


def render_pdf_page(
    pdf_path: Path,
    page_number: int = 1,
    output_dir: Path = Path("artifacts/page_images"),
    dpi: int = 200,
) -> RenderedPage:
    """Render a 1-indexed PDF page to a PNG image and return its metadata."""
    if not pdf_path.exists():
        raise PDFRenderError(f"PDF file not found: {pdf_path}")
    if dpi < 72 or dpi > 600:
        raise PDFRenderError(f"DPI must be between 72 and 600, got {dpi}")

    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        raise PDFRenderError(f"Failed to open PDF '{pdf_path}': {exc}") from exc

    try:
        total_pages = len(doc)
        if total_pages == 0:
            raise PDFRenderError(f"PDF has no pages: {pdf_path}")
        if page_number < 1 or page_number > total_pages:
            raise PDFRenderError(
                f"Requested page {page_number} out of range (1..{total_pages}) for '{pdf_path.name}'."
            )

        page = doc[page_number - 1]
        zoom = dpi / 72.0
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)

        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / f"{pdf_path.stem}_page_{page_number}.png"
        pix.save(str(out_path))

        return RenderedPage(
            document_name=pdf_path.name,
            pdf_path=str(pdf_path),
            page_number=page_number,
            total_pages=total_pages,
            dpi=dpi,
            image_path=str(out_path),
            width=pix.width,
            height=pix.height,
        )
    finally:
        doc.close()

