# Standardized Reliability Reason Codes & Severities

Every `ReliabilityFinding` records a standardized `reason_code` and `severity` (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`):

| Reason Code | Severity | Meaning |
|---|---|---|
| `UNSUPPORTED_ACCEPTANCE` | `CRITICAL` | A decision was proposed as `ACCEPT` without valid supporting evidence. |
| `MISSING_EVIDENCE` | `CRITICAL` / `HIGH` | Required supporting evidence or requirement record is missing or empty. |
| `INVALID_SOURCE_REFERENCE` | `HIGH` | Source document or `source_text` reference is missing or belongs to another analysis. |
| `PAGE_REFERENCE_MISMATCH` | `HIGH` | Referenced `source_page` is `< 1` or exceeds the document's `page_count`. |
| `UNREADABLE_DOCUMENT` | `HIGH` | One or more `DocumentPage` records have `is_readable == False`. |
| `AMBIGUOUS_TENDER_CLAUSE` | `MEDIUM` | Requirement is marked `AMBIGUOUS` in the tender. |
| `UNSUPPORTED_INFERENCE` | `MEDIUM` | Requirement was inferred (`evidence_type == "INFERRED"`) rather than explicitly stated. |
| `CONTRADICTORY_EVIDENCE` | `HIGH` | Conflicting `business_name` or `gstin` values detected across supporting documents. |
| `EXPIRED_CERTIFICATE` | `HIGH` | Extracted `expiry_date` on a supporting certificate is in the past. |
| `STALE_COMPLIANCE_DECISION` | `HIGH` | A corrigendum or requirement update occurred after the compliance decision was created. |
| `MODEL_INFERENCE_FAILURE` | `HIGH` | One or more `RawInferenceOutput` records have `status != "success"`. |
| `INCOMPLETE_DOCUMENT_PROCESSING` | `HIGH` | Document processing did not complete for all pages. |
| `INSUFFICIENT_FINANCIAL_PROOF` | `HIGH` | Financial proof does not satisfy tender turnover thresholds. |
| `UNVERIFIED_EXPERIENCE` | `MEDIUM` | Experience certificate lacks required completion/value verification. |

