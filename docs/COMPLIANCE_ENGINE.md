# Compliance Engine (`docs/COMPLIANCE_ENGINE.md`)

- **Service:** `backend/app/services/compliance_service.py` (`run_compliance_analysis_job`).
- **Workflow:** Extracts structured evidence from uploaded bidder supporting PDFs (`COMPANY_REGISTRATION`, `GST_CERTIFICATE`, `FINANCIAL_STATEMENT`, `EXPERIENCE_CERTIFICATE`, `EMD_DOCUMENT`, `SUPPORTING`) via Patram 1.5 (or explicit `use_synthetic_fixture=True`), matches evidence to `TenderRequirement` rows, runs specialized validators, and persists versioned `ComplianceDecision` rows (`is_current=True`, linking `previous_decision_id`).

