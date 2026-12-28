# Actionable Reporting & Export Engine

## Architecture

- **Service**: `backend/app/services/report_service.py`
- **Model**: `GeneratedReport` (`backend/app/models/generated_report.py`)
- **Migration**: `backend/alembic/versions/0008_milestone10_queries_reports.py`
- **PDF Engine**: ReportLab (`SimpleDocTemplate`, `Paragraph`, `Table`, page-numbered headers/footers, BidRakshak AI `#10243A` / `#2563EB` / `#F5F7FA` palette).

## Report Versioning & Snapshot Integrity

- Every `POST /api/v1/analyses/{analysis_id}/reports/generate` call builds an immutable `snapshot_json` from persisted DB records, increments `report_version` (`1, 2, 3, ...`), computes a SHA-256 `file_checksum`, and writes to `<STORAGE_PATH>/reports/<analysis_id>/`.
- Existing report versions are never overwritten.
- `storage_path` is never exposed in API responses.

