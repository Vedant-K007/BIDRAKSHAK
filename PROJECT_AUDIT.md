# BidRakshak AI — Complete Repository & Feature Audit (`PROJECT_AUDIT.md`)

**Audit Date:** 2026-12-28  
**Scope:** Full inspection of `src/`, `app.py`, `scripts/`, `fixtures/`, `dataset/`, `tests/`, `eval.py`, and `data/bidrakshak.db`.

---

## 1. Module & Feature Classification

| Feature / Module | Location(s) | Classification | Honest Assessment & Gaps Found |
|---|---|---|---|
| **Patram 1.5 Integration** | `src/patram/config.py`, `exceptions.py`, `loader.py`, `inference.py` | **Blocked by external dependency** (Code: **Fully functional**) | Official `bharatgenai/Patram1.5-7B` Transformers & `vLLM` interfaces work and fail honestly (`PatramAccessError` HTTP 401 on gated repo; `torch 2.11.0+cpu`, RTX 3050 6 GB VRAM). **Gap:** Formal 5-state enum (`PATRAM_CONNECTED`, `PATRAM_LOADING`, `PATRAM_UNAVAILABLE`, `SYNTHETIC_FIXTURE_MODE`, `INFERENCE_FAILED`) and retry-on-failure flow not yet implemented. Legacy duplicate exists in `src/bidrakshak/inference/`. |
| **PDF Ingestion & Quality** | `src/ingestion/pdf_renderer.py`, `src/risk_intelligence/quality_and_injection.py` | **Fully functional** | PyMuPDF renders pages to PNG; OpenCV checks blur, skew, resolution, contrast, border crop; prompt-injection patterns flagged. |
| **Tender Requirement Extraction** | `src/extraction/schemas.py`, `normalizers.py`, `validators.py`, `tender_extractor.py` | **Fully functional** | 6-category Pydantic schemas, Indian currency/date normalization preserving raw text, dual-prompt support, per-page status tracking. |
| **Zero Silent Errors Engine** | `src/reliability/decision_engine.py`, `disagreement.py`, `re_read.py`, `audit.py` | **Fully functional** | Dual-attempt comparison, targeted re-read, injection screening, `ACCEPT | SEND_FOR_REVIEW | ABSTAIN`. |
| **SQLite Persistence Layer** | `src/pipeline/orchestrator.py` (`AnalysisRunStore`), `src/proofgraph/persistence.py` | **Partially functional** | Currently stores only 2 JSON-blob tables (`analysis_runs`, `proof_graphs`). **Gap:** Missing normalized relational SQLite schema with foreign keys for all 14 entities (`analyses`, `documents`, `document_pages`, `raw_inference_outputs`, `tender_requirements`, `supporting_evidence`, `compliance_decisions`, `clause_versions`, `corrigenda`, `experience_certificates`, `similar_work_evaluations`, `contradictions`, `prebid_queries`, `audit_events`), and missing Delete/Update CRUD. |
| **Home / Overview (UI)** | `app.py` | **Partially functional** | Displays real SQLite recent analyses, decision counts, and top actions. **Gap:** Lacks model connectivity indicator badge, delete-analysis action, and clear empty/loading/error component system. |
| **New Analysis (UI & Flow)** | `app.py`, `src/pipeline/orchestrator.py` | **Partially functional** | Uploads & validates PDFs (including path traversal protection). **Gap:** Missing `analysis_name`, `tender_reference`, optional `business_profile` inputs, and document-preservation + retry when Patram is unavailable. |
| **Analysis Workspace (UI)** | `app.py` | **Fully functional** | 2-panel viewer with document selector, page prev/next/input, zoom slider, requirement details, evidence quotes, jump-to-page, and Patram provenance expander. |
| **Knockout-First Screen** | `app.py`, `src/risk_intelligence/knockout_screen.py` | **Fully functional** | Prioritizes disqualifiers, missing evidence, contradictions, and quality/injection warnings with jump-to-page buttons. |
| **Compliance Matrix** | `app.py` | **Fully functional** | Filterable by decision and search query, backed by real `DecisionSummary`. |
| **ProofGraph** | `app.py`, `src/proofgraph/` | **Fully functional** | 5-stage verification flags, unlinked upload detection, jump-to-source-page. |
| **ClauseDrift** | `app.py`, `src/clausedrift/` | **Partially functional** | Side-by-side diff and stale-`ACCEPT` prevention work. **Gap:** Cannot yet upload a corrigendum directly on the ClauseDrift page to re-evaluate an existing persisted analysis. |
| **Similar-Work Solver** | `app.py`, `src/similar_work/` | **Partially functional** | Backend solver is fully functional and wired in synthetic demo mode. **Gap:** `run_full_analysis` does not yet wire extracted `technical` criteria + certificates into `SimilarWorkSolver`, and UI lacks interactive certificate evaluation on an existing run. |
| **Contradiction Radar** | `app.py`, `src/risk_intelligence/contradiction_radar.py` | **Partially functional** | Backend detector works and is wired in synthetic demo mode. **Gap:** `run_full_analysis` leaves `contradictions=[]` for live uploads. |
| **Pre-Bid Query Centre** | `app.py`, `src/risk_intelligence/prebid.py` | **Fully functional** | Drafts questions from real ambiguous/conflicting clauses with explicit deadline only when stated. |
| **Reports** | `app.py`, `src/pipeline/report_generator.py` | **Fully functional** | Generates downloadable Markdown & JSON reports from persisted `AnalysisBundle`. |
| **Settings** | `app.py`, `scripts/check_environment.py` | **Fully functional** | Shows real environment diagnostics, redacted config, SQLite size & run count. |
| **Evaluation & Security** | `eval.py`, `dataset/`, `tests/` (54 tests) | **Fully functional** (Synthetic dataset) | 54/54 pytest tests pass; `eval.py` compares 3 configurations on 10 held-out synthetic cases. |

---

## 2. Prioritized Transformation Plan (Stages B–I)

1. **Stage B (Architecture & Imports):** Reconcile legacy `src/bidrakshak/` into `src/patram/` (or remove redundant duplicate while keeping all tests green) and add the explicit 5-state `PatramConnectionStatus` model (`PATRAM_CONNECTED`, `PATRAM_LOADING`, `PATRAM_UNAVAILABLE`, `SYNTHETIC_FIXTURE_MODE`, `INFERENCE_FAILED`).
2. **Stage C (Relational SQLite Persistence & Document Storage):** Implement `src/db/repository.py` with normalized SQLite tables + foreign keys for all 14 entities (`analyses`, `documents`, `document_pages`, `raw_inference_outputs`, `tender_requirements`, `supporting_evidence`, `compliance_decisions`, `clause_versions`, `corrigenda`, `experience_certificates`, `similar_work_evaluations`, `contradictions`, `prebid_queries`, `audit_events`) and full Create/Read/Update/Delete support.
3. **Stage D–F (Pipeline Integration):** Wire `analysis_name`, `tender_reference`, `business_profile`, document preservation on Patram failure + retry inference, live `SimilarWorkSolver`, live `ContradictionRadar`, and incremental corrigendum upload + re-evaluation on `ClauseDrift`.
4. **Stage G–I (UI Polish, Testing, Demo):** Add persistent model connectivity indicator, delete/reopen analysis on Home, interactive ClauseDrift & Similar-Work forms, comprehensive DB + workflow tests, and final verification.

