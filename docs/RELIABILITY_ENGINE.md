# Reliability Engine Architecture

## Overview

The Milestone 7 Zero Silent Errors Reliability Engine independently audits every current `ComplianceDecision` in an analysis via `run_reliability_validation` in `backend/app/services/reliability_service.py`.

## Components

- **ORM Models**:
  - `ReliabilityFinding` (`backend/app/models/reliability_finding.py`): Persists each detected reliability issue, reason code, severity, affected documents, page references, recommended action, and resolution state (`OPEN` / `RESOLVED`).
  - `ReliabilityValidationRecord` (`backend/app/models/reliability_validation.py`): Persists decision-level provenance (`proposed_decision`, `validated_decision`, `was_downgraded`, `downgrade_reason`, `validation_checks`, `failed_checks`, `reason_codes`, `rule_version`) and optional human override metadata.
- **Database Migration**:
  - `backend/alembic/versions/0005_milestone7_reliability.py`
- **Service Layer**:
  - `run_reliability_validation` and `get_reliability_dashboard` in `backend/app/services/reliability_service.py`
- **API Endpoints** (`backend/app/api/v1/endpoints/reliability.py`):
  - `POST /api/v1/analyses/{analysis_id}/reliability/validate`
  - `GET /api/v1/analyses/{analysis_id}/reliability/dashboard`
  - `GET /api/v1/analyses/{analysis_id}/reliability/findings`
  - `GET /api/v1/reliability/findings/{finding_id}`
  - `POST /api/v1/reliability/findings/{finding_id}/resolve`
  - `GET /api/v1/analyses/{analysis_id}/reliability/provenance`
  - `POST /api/v1/reliability/decisions/{decision_id}/override`
- **Frontend Workspace**:
  - `frontend/src/pages/ReliabilityDashboard.tsx` (route `/reliability`)

