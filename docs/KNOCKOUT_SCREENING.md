# Knockout-First Screening

## Purpose

Surfaces potentially disqualifying tender conditions and missing mandatory proofs before MSME bidders invest time preparing a bid.

## Priority Order (`backend/app/services/knockout_service.py`)

1. `DISQUALIFICATION_CLAUSE` (`CRITICAL`) — Explicit rejection/blacklisting/disqualification wording.
2. `MISSING_MANDATORY_EVIDENCE` (`CRITICAL`) — Missing supporting proof for non-metadata requirements.
3. `UNMET_FINANCIAL_ELIGIBILITY` (`HIGH`)
4. `UNMET_EXPERIENCE_ELIGIBILITY` (`HIGH`)
5. `EMD_OR_EXEMPTION_ISSUE` (`HIGH`)
6. `EXPIRED_CERTIFICATE` (`HIGH`)
7. `UNRESOLVED_CORRIGENDUM` (`HIGH`) — Stale decisions flagged by ClauseDrift.
8. `CRITICAL_CONTRADICTION` (`CRITICAL` / `HIGH`) — Open conflicts from Contradiction Radar.
9. `OTHER_MANDATORY_REVIEW` (`MEDIUM`)

## Action Workflow

Users can update `action_status` (`PENDING`, `IN_PROGRESS`, `RESOLVED`) via `PATCH /api/v1/knockout/findings/{finding_id}/action`. Marking an action `RESOLVED` does **not** automatically change `compliance_decision`.

