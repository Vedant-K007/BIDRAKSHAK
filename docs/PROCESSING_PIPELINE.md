# Processing Pipeline (`docs/PROCESSING_PIPELINE.md`)

## Stages (`JobStatus`)
1. `UPLOADED` — Original PDF validated and stored; `ProcessingJob` persisted.
2. `VALIDATING` — Stored PDF verified on disk and checked for encryption.
3. `EXTRACTING_METADATA` — PyMuPDF document metadata & page count recorded.
4. `PROCESSING_PAGES` — Page dimensions and text layer extracted.
5. `RENDERING_PAGES` — Pages rendered to PNGs and screened via OpenCV `DocumentQualityAnalyzer`.
6. `COMPLETED` — All `DocumentPage` rows persisted; `AuditEvent` logged.
7. `FAILED` — Error details persisted on `ProcessingJob`; eligible for `POST /api/v1/jobs/{job_id}/retry`.

