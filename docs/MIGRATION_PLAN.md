# BidRakshak AI — Full-Stack Migration Plan (`docs/MIGRATION_PLAN.md`)

**Date:** 2026-12-28  
**Goal:** Migrate BidRakshak AI from `app.py` (Streamlit + SQLite JSON blobs) to `frontend/` (React + TypeScript + Vite + Tailwind + shadcn/ui) + `backend/` (FastAPI + PostgreSQL + SQLAlchemy + Alembic) while preserving all working Patram 1.5, ingestion, extraction, reliability, ProofGraph, ClauseDrift, Similar-Work, and Risk Intelligence logic.

---

## 1. Detailed Module-to-Architecture Mapping

| Old Streamlit / `src/` Module | New FastAPI Service (`backend/app/services/`) | Database Model(s) (`backend/app/models/`) | Frontend Page (`frontend/src/pages/`) | API Endpoint(s) |
|---|---|---|---|---|
| `app.py` (Home / Overview) | `DashboardService` | `Analysis`, `ProcessingJob`, `ComplianceDecision` | `Dashboard.tsx` | `GET /api/v1/dashboard/summary`, `GET /api/v1/dashboard/recent-analyses` |
| `app.py` (New Analysis) + `src/pipeline/orchestrator.py` | `AnalysisService`, `DocumentService`, `JobService` | `Analysis`, `Document`, `DocumentPage`, `ProcessingJob` | `NewAnalysis.tsx` | `POST /api/v1/analyses`, `POST /api/v1/analyses/{id}/documents`, `POST /api/v1/analyses/{id}/process`, `GET /api/v1/jobs/{id}` |
| `app.py` (Analysis Workspace) + `src/ingestion/pdf_renderer.py` | `DocumentService`, `ExtractionService` | `Document`, `DocumentPage`, `TenderRequirement`, `ComplianceDecision` | `AnalysisWorkspace.tsx` | `GET /api/v1/documents/{id}/pages/{p}`, `GET /api/v1/analyses/{id}/requirements` |
| `app.py` (Knockout-First) + `src/risk_intelligence/knockout_screen.py` | `RiskService` | `ComplianceDecision`, `Contradiction`, `SupportingEvidence` | `KnockoutScreen.tsx` | `GET /api/v1/analyses/{id}/compliance` |
| `app.py` (Compliance Matrix) + `src/reliability/` | `ComplianceService` | `TenderRequirement`, `ComplianceDecision`, `AuditEvent` | `ComplianceMatrix.tsx` | `GET /api/v1/analyses/{id}/compliance` |
| `app.py` (ProofGraph) + `src/proofgraph/` | `EvidenceService` (`backend/app/evidence/`) | `SupportingEvidence`, `TenderRequirement`, `Document` | `ProofGraph.tsx` | `GET /api/v1/analyses/{id}/evidence`, `GET /api/v1/evidence/{id}` |
| `app.py` (ClauseDrift) + `src/clausedrift/` | `ClauseDriftService` (`backend/app/clausedrift/`) | `Corrigendum`, `ClauseVersion`, `ComplianceDecision` | `ClauseDrift.tsx` | `POST /api/v1/analyses/{id}/corrigenda`, `GET /api/v1/analyses/{id}/changes`, `POST /api/v1/analyses/{id}/reevaluate` |
| `app.py` (Similar-Work Solver) + `src/similar_work/` | `ExperienceService` (`backend/app/similar_work/`) | `ExperienceCertificate`, `ExperienceEvaluation` | `SimilarWork.tsx` | `POST /api/v1/analyses/{id}/evaluate-experience`, `GET /api/v1/analyses/{id}/experience-results` |
| `app.py` (Contradiction Radar) + `src/risk_intelligence/contradiction_radar.py` | `RiskService` | `Contradiction`, `Document` | `ContradictionRadar.tsx` | `GET /api/v1/analyses/{id}/contradictions` |
| `app.py` (Pre-Bid Query Centre) + `src/risk_intelligence/prebid.py` | `PreBidService` | `PreBidQuery`, `TenderRequirement` | `PreBidQueries.tsx` | `GET /api/v1/analyses/{id}/queries`, `POST /api/v1/analyses/{id}/queries/generate` |
| `app.py` (Reports) + `src/pipeline/report_generator.py` | `ReportService` (`backend/app/reporting/`) | `GeneratedReport`, `Analysis` | `Reports.tsx` | `POST /api/v1/analyses/{id}/reports`, `GET /api/v1/reports/{id}/download` |
| `app.py` (Settings) + `src/patram/` | `SystemService` | `User`, `BusinessProfile` | `Settings.tsx` | `GET /api/v1/system/health`, `GET /api/v1/system/model-status`, `GET /api/v1/auth/me` |

---

## 2. Migration Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| **Long-running Patram inference blocking HTTP workers** | Request timeouts in FastAPI | Run inference in background tasks (`ProcessingJob`) and expose polling via `GET /api/v1/jobs/{job_id}`. |
| **Missing local GPU / `HF_TOKEN` crashing API startup** | Entire backend fails to boot | Keep `PatramLoader` lazy (loaded on demand, not at FastAPI `lifespan` startup); report `PATRAM_UNAVAILABLE` via `/api/v1/system/model-status`. |
| **Breaking existing 54 tests during migration** | Regression in core logic | Preserve `src/` and `app.py` intact until React + FastAPI replacement is verified; copy reusable packages into `backend/app/` and test both. |
| **PostgreSQL driver missing (`psycopg2`)** | Alembic/SQLAlchemy cannot connect to Postgres | Include `psycopg2-binary>=2.9.9` in `backend/requirements.txt` and verify connection in Milestone 2. |
| **Unauthorized cross-user document access** | Data leak across MSME accounts | Enforce `analysis.user_id == current_user.id` on every analysis, document, page image, and report endpoint. |
