# Decision Validation Rules (`RULE_VERSION = "1.0.0"`)

Each `ComplianceDecision` is evaluated independently against the following deterministic checks in `backend/app/services/reliability_service.py`:

| Check | Description | Failure Action | Reason Code | Severity |
|---|---|---|---|---|
| `requirement_exists` | Tender requirement record exists in the analysis | Downgrade `ACCEPT` -> `ABSTAIN` | `MISSING_EVIDENCE` | `CRITICAL` |
| `tender_source_valid` | Tender document exists, `source_page` is within `1..page_count`, and `source_text` is non-empty | Downgrade `ACCEPT` -> `ABSTAIN` | `PAGE_REFERENCE_MISMATCH` / `INVALID_SOURCE_REFERENCE` | `HIGH` |
| `explicit_clause_check` | Requirement is not inferred (`evidence_type != "INFERRED"`) | Downgrade `ACCEPT` -> `SEND_FOR_REVIEW` | `UNSUPPORTED_INFERENCE` | `MEDIUM` |
| `supporting_evidence_present` | Supporting evidence record exists, belongs to analysis, has valid `source_page`, and non-empty `source_text`/`field_value` | Downgrade `ACCEPT` -> `ABSTAIN` | `UNSUPPORTED_ACCEPTANCE` / `MISSING_EVIDENCE` / `PAGE_REFERENCE_MISMATCH` | `CRITICAL` / `HIGH` |
| `certificate_validity` | If `extracted_fields.expiry_date` is present and earlier than current UTC date, flag expired certificate | Downgrade `ACCEPT` -> `ABSTAIN` | `EXPIRED_CERTIFICATE` | `HIGH` |
| `cross_document_consistency` | Detect conflicting normalized `business_name` or `gstin` across `SupportingEvidence` in the same analysis | Downgrade `ACCEPT` -> `SEND_FOR_REVIEW` | `CONTRADICTORY_EVIDENCE` | `HIGH` |
| `decision_freshness` | Detect if any `Corrigendum` or `TenderRequirement.updated_at` is newer than `ComplianceDecision.created_at` | Downgrade `ACCEPT` -> `SEND_FOR_REVIEW` | `STALE_COMPLIANCE_DECISION` | `HIGH` |
| `document_readability` | Detect any `DocumentPage` with `is_readable == False` | Downgrade `ACCEPT` -> `SEND_FOR_REVIEW` | `UNREADABLE_DOCUMENT` | `HIGH` |
| `model_inference_status` | Detect any `RawInferenceOutput` with `status != "success"` | Record finding | `MODEL_INFERENCE_FAILURE` | `HIGH` |

## Downgrade Policy

`_downgrade(current, target)` strictly enforces `ACCEPT (0) -> SEND_FOR_REVIEW (1) -> ABSTAIN (2)`. A decision can only become more conservative; it is never upgraded automatically.

