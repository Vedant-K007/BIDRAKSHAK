# Similar-Work Solver — BidRakshak AI

## Purpose

Evaluates extracted bidder experience certificates and projects (`ExperienceCertificate`, `ExperienceProject`) against the tender's exact experience requirements (`TenderRequirement` in `EXPERIENCE` / `TECHNICAL_ELIGIBILITY`).

## Implementation

- **Models**: `ExperienceCertificate`, `ExperienceProject`, `ExperienceEvaluation`
- **Migration**: `backend/alembic/versions/0007_milestone9_intelligence.py`
- **Service**: `extract_experience_projects` and `evaluate_experience` in `backend/app/services/similar_work_service.py`
- **Endpoints**:
  - `POST /api/v1/analyses/{analysis_id}/similar-work/extract`
  - `GET /api/v1/analyses/{analysis_id}/similar-work/projects`
  - `POST /api/v1/analyses/{analysis_id}/similar-work/evaluate`
- **Frontend**: `frontend/src/pages/SimilarWork.tsx` (`/similar-work`)

