# Export Security — BidRakshak AI

## CSV Formula-Injection Protection

`sanitize_csv_cell()` in `backend/app/services/report_service.py` prefixes any cell value starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with a single quote (`'`) in exported CSVs (`compliance.csv`, `findings.csv`, `pre-bid-queries.csv`) while leaving original database values untouched.

## Authenticated Downloads & Path Isolation

- All report downloads (`GET /api/v1/reports/{report_id}/download`) and CSV exports require JWT authentication (`get_current_user`) and analysis ownership verification (`_get_owned_analysis`).
- Internal `storage_path` is omitted from `GeneratedReportResponse`.
- Every report generation and download is logged in `AuditEvent` (`REPORT_GENERATED`, `REPORT_DOWNLOADED`).

