# Document Ingestion (`docs/DOCUMENT_INGESTION.md`)

- **Supported Categories (`DocumentRole`):** `TENDER`, `CORRIGENDUM`, `COMPANY_REGISTRATION`, `GST_CERTIFICATE`, `FINANCIAL_STATEMENT`, `EXPERIENCE_CERTIFICATE`, `EMD_DOCUMENT`, `SUPPORTING`.
- **Validation:** Extension `.pdf`, MIME `application/pdf` / `application/octet-stream`, `%PDF-` signature, max size (`MAX_UPLOAD_SIZE_MB=25`), path-traversal rejection, non-encrypted PyMuPDF check, `page_count > 0`, and SHA-256 duplicate detection per analysis (`409`).
- **PyMuPDF Extraction:** Extracts PDF metadata, per-page dimensions (`width_pt`, `height_pt`), text layer (`page.get_text("text")`), and renders PNG page images at configurable `RENDER_DPI` (default `150`).

