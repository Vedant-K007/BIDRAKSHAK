# BidRakshak AI — PostgreSQL Database Design (`docs/DATABASE_DESIGN.md`)

**Engine:** PostgreSQL 17 (`psql 17.6`)  
**ORM & Migrations:** SQLAlchemy 2.0 + Alembic  
**Primary Keys:** UUID (`uuid.UUID`) across all core entities, with `created_at` / `updated_at` UTC timestamps.  
**File Storage:** Uploaded PDFs, rendered PNGs, raw JSON outputs, and generated reports are stored under `storage/` outside the database; only verified relative/storage paths and SHA-256 checksums are persisted in PostgreSQL.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ BUSINESS_PROFILES : owns
    USERS ||--o{ ANALYSES : creates
    BUSINESS_PROFILES ||--o{ ANALYSES : contextualizes

    ANALYSES ||--o{ DOCUMENTS : contains
    ANALYSES ||--o{ PROCESSING_JOBS : executes
    ANALYSES ||--o{ TENDER_REQUIREMENTS : extracts
    ANALYSES ||--o{ CORRIGENDA : includes
    ANALYSES ||--o{ EXPERIENCE_CERTIFICATES : evaluates
    ANALYSES ||--o{ CONTRADICTIONS : detects
    ANALYSES ||--o{ PRE_BID_QUERIES : drafts
    ANALYSES ||--o{ GENERATED_REPORTS : exports
    ANALYSES ||--o{ AUDIT_EVENTS : logs

    DOCUMENTS ||--o{ DOCUMENT_PAGES : renders
    DOCUMENT_PAGES ||--o{ RAW_INFERENCE_OUTPUTS : produces
    PROCESSING_JOBS ||--o{ RAW_INFERENCE_OUTPUTS : tracks

    TENDER_REQUIREMENTS ||--o{ SUPPORTING_EVIDENCE : maps_to
    DOCUMENTS ||--o{ SUPPORTING_EVIDENCE : sources
    TENDER_REQUIREMENTS ||--o{ COMPLIANCE_DECISIONS : decides
    TENDER_REQUIREMENTS ||--o{ CLAUSE_VERSIONS : versions
    CORRIGENDA ||--o{ CLAUSE_VERSIONS : introduces

    EXPERIENCE_CERTIFICATES ||--o{ EXPERIENCE_EVALUATIONS : assessed_in
    TENDER_REQUIREMENTS ||--o{ EXPERIENCE_EVALUATIONS : governed_by
```

---

## 2. Core Tables & Key Columns

1. **`users`**: `id (UUID PK)`, `email (unique)`, `hashed_password`, `full_name`, `is_active`, `created_at`, `updated_at`.
2. **`business_profiles`**: `id (UUID PK)`, `user_id (FK -> users.id)`, `company_name`, `udyam_number`, `gstin`, `pan_masked`, `annual_turnover_inr`, `created_at`.
3. **`analyses`**: `id (UUID PK)`, `user_id (FK -> users.id)`, `business_profile_id (FK nullable)`, `name`, `tender_reference`, `status (DRAFT|PROCESSING|COMPLETED|FAILED)`, `model_state`, `is_synthetic_fixture`, `created_at`, `updated_at`.
4. **`documents`**: `id (UUID PK)`, `analysis_id (FK -> analyses.id ON DELETE CASCADE)`, `doc_role (TENDER|CORRIGENDUM|SUPPORTING)`, `original_filename`, `storage_path`, `sha256`, `file_size_bytes`, `page_count`, `created_at`.
5. **`document_pages`**: `id (UUID PK)`, `document_id (FK -> documents.id ON DELETE CASCADE)`, `page_number`, `image_path`, `width_px`, `height_px`, `is_readable`, `quality_warnings (JSONB)`, `injection_warnings (JSONB)`.
6. **`processing_jobs`**: `id (UUID PK)`, `analysis_id (FK -> analyses.id ON DELETE CASCADE)`, `status (PENDING|RUNNING|COMPLETED|FAILED)`, `progress_pct`, `current_step`, `error_message`, `started_at`, `finished_at`.
7. **`raw_inference_outputs`**: `id (UUID PK)`, `document_page_id (FK -> document_pages.id)`, `job_id (FK -> processing_jobs.id)`, `attempt_index`, `model_id`, `revision`, `backend`, `prompt_text`, `raw_output`, `status`, `error_type`, `latency_ms`, `created_at`.
8. **`tender_requirements`**: `id (UUID PK)`, `analysis_id (FK)`, `requirement_key`, `category`, `requirement_name`, `extracted_value`, `normalized_value (JSONB)`, `source_document_id (FK)`, `source_page`, `source_text`, `extraction_status`, `evidence_type`.
9. **`supporting_evidence`**: `id (UUID PK)`, `analysis_id (FK)`, `requirement_id (FK)`, `document_id (FK)`, `page_number`, `extracted_text`, `doc_category`, `valid_until_raw`, `currency_status`, `contradicts`, `created_at`.
10. **`compliance_decisions`**: `id (UUID PK)`, `analysis_id (FK)`, `requirement_id (FK)`, `decision (ACCEPT|SEND_FOR_REVIEW|ABSTAIN)`, `reason`, `validation_checks (JSONB)`, `unresolved_issues (JSONB)`, `is_current`, `created_at`.
11. **`corrigenda`**: `id (UUID PK)`, `analysis_id (FK)`, `document_id (FK)`, `corrigendum_number`, `issued_date_raw`, `precedence_instruction`, `created_at`.
12. **`clause_versions`**: `id (UUID PK)`, `requirement_id (FK)`, `corrigendum_id (FK nullable)`, `version_index`, `document_name`, `page_number`, `value`, `clause_text`, `effective_status`, `is_superseded`, `created_at`.
13. **`experience_certificates`**: `id (UUID PK)`, `analysis_id (FK)`, `document_id (FK)`, `page_number`, `project_name`, `extracted_value_raw`, `extracted_value_inr`, `completion_date_raw`, `completion_status`, `project_description`.
14. **`experience_evaluations`**: `id (UUID PK)`, `analysis_id (FK)`, `certificate_id (FK)`, `requirement_id (FK nullable)`, `qualification_status`, `reason`, `checks_passed (JSONB)`, `checks_failed (JSONB)`, `created_at`.
15. **`contradictions`**: `id (UUID PK)`, `analysis_id (FK)`, `field_category`, `field_key`, `severity`, `doc_a_id (FK)`, `page_a`, `value_a`, `doc_b_id (FK)`, `page_b`, `value_b`, `explanation`, `resolution_status`.
16. **`pre_bid_queries`**: `id (UUID PK)`, `analysis_id (FK)`, `requirement_id (FK nullable)`, `exact_clause`, `source_document`, `source_page`, `ambiguity_summary`, `draft_question`, `official_query_deadline`, `created_at`.
17. **`generated_reports`**: `id (UUID PK)`, `analysis_id (FK)`, `format (MARKDOWN|JSON)`, `storage_path`, `created_at`.
18. **`audit_events`**: `id (UUID PK)`, `analysis_id (FK)`, `event_type`, `requirement_key`, `details (JSONB)`, `created_at`.

