# Reliability Evaluation Methodology

## Evaluation Scope

Milestone 7 is evaluated in `backend/tests/test_milestone7_reliability.py` using isolated SQLite-backed FastAPI integration tests covering:

1. Valid supported requirement vs. global contradiction/readability checks.
2. Unsupported `ACCEPT` (no supporting evidence) -> downgraded to `ABSTAIN` (`UNSUPPORTED_ACCEPTANCE`, `CRITICAL`).
3. Out-of-bounds tender `source_page` (`99 > 2`) -> downgraded to `ABSTAIN` (`PAGE_REFERENCE_MISMATCH`).
4. Empty supporting evidence text (`NOT_FOUND`) -> downgraded to `ABSTAIN`.
5. Missing supporting `source_text` / `field_value`.
6. Inferred / `AMBIGUOUS` tender clause -> downgraded to `SEND_FOR_REVIEW` (`AMBIGUOUS_TENDER_CLAUSE`).
7. Cross-document `business_name` contradiction (`Alpha Tech Pvt Ltd` vs. `Beta Enterprises LLP`) -> `CONTRADICTORY_EVIDENCE`.
8. Expired certificate (`expiry_date: 2024-01-01`) -> downgraded to `ABSTAIN` (`EXPIRED_CERTIFICATE`).
9. Corrigendum newer than decision -> `STALE_COMPLIANCE_DECISION`.
10. Unreadable `DocumentPage` (`is_readable=False`) -> `UNREADABLE_DOCUMENT`.
11. Failed `RawInferenceOutput` (`status="failed"`) -> `MODEL_INFERENCE_FAILURE`.
12. Finding resolution, human override preservation, audit events, and cross-user `403` ownership check.

## Note on Live Patram 1.5 Execution

Live `bharatgenai/Patram1.5-7B` inference is not executed in this local test environment (`torch 2.11.0+cpu`, 6 GB VRAM, no `HF_TOKEN`). Tests validate deterministic reliability rules against structured DB records without fabricating live Patram outputs.

