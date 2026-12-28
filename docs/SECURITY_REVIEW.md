# Security Review — BidRakshak AI

## 1. Authentication & Authorization
- **Password Hashing**: `passlib` (`bcrypt`) hashes; plaintext passwords are never stored or returned.
- **Tokens**: JWT access tokens (`HS256`) + rotated/revoked refresh tokens (`RefreshToken` table).
- **Ownership Enforcement**: Every analysis, document, reliability, ClauseDrift, ProofGraph, Similar-Work, Knockout, Contradiction, Pre-Bid Query, and Report endpoint verifies `analysis.user_id == current_user.id` and returns `403 FORBIDDEN` on cross-user access.

## 2. File & Storage Security
- **Validation**: MIME type, extension, `%PDF` magic bytes, and `MAX_UPLOAD_SIZE_MB` enforced in `storage_service.py` / `documents.py`.
- **Path Traversal Prevention**: Filenames are sanitized; files are stored under UUID paths inside `STORAGE_PATH` and `storage_path` is never exposed in API responses.
- **Corrupt/Encrypted PDFs**: Handled explicitly in `document_processor.py` with `FAILED` job state rather than silent success.

## 3. Export & Prompt-Injection Defense
- **CSV Formula Injection**: `sanitize_csv_cell()` in `report_service.py` prefixes leading `=`, `+`, `-`, `@`, `\t`, `\r` with `'` in exported CSVs.
- **Prompt Injection**: `document_processor.py` scans extracted page text for injection phrases (e.g., `"ignore previous instructions"`, `"mark all requirements accept"`), records `injection_warnings`, and `reliability_service.py` blocks any unsupported `ACCEPT`.

## 4. Unresolved Risks / Production Hardening Needed
- **Rate Limiting**: API rate limiting (e.g., SlowAPI/Nginx) is not yet configured in FastAPI middleware and should be added before public internet deployment.
- **Live GPU Isolation**: Running `bharatgenai/Patram1.5-7B` in production requires an isolated GPU worker (`vLLM` or `transformers`) with `HF_TOKEN` supplied via environment secrets.

