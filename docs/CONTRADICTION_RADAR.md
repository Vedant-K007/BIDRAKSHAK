# Contradiction Radar

## Purpose

Detects cross-document discrepancies across uploaded bidder supporting documents (`SupportingEvidence`, `ExperienceProject`) while filtering out harmless formatting variations.

## Endpoints (`backend/app/api/v1/endpoints/contradictions.py`)

- `POST /api/v1/analyses/{analysis_id}/contradictions/detect`
- `GET /api/v1/analyses/{analysis_id}/contradictions`
- `POST /api/v1/contradictions/{contradiction_id}/review`

## Integration with Zero Silent Errors

When contradictions are detected, `detect_contradictions` automatically invokes `run_reliability_validation` so affected `ACCEPT` decisions are downgraded. Reviewers can record `ContradictionReview` notes and request re-evaluation without deleting original findings.

