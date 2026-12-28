# Storage Architecture (`docs/STORAGE_ARCHITECTURE.md`)

- **Root:** Configurable via `STORAGE_PATH` (default `../storage` relative to `backend/`).
- **Hierarchy:**
  - Original PDFs: `storage/uploads/<user_id>/<analysis_id>/<document_id>/original.pdf`
  - Rendered Page PNGs: `storage/page_images/<user_id>/<analysis_id>/<document_id>/page_<n>.png`
- **Security:** Files are stored outside PostgreSQL; only relative storage paths and SHA-256 digests are persisted. All downloads and page-image streams verify JWT authentication and `analysis.user_id == current_user.id`.

