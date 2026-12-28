# ClauseDrift — Corrigendum & Amendment Intelligence

## Overview

ClauseDrift detects, classifies, and tracks changes between original tender documents and subsequent corrigenda or amendments in `backend/app/services/clausedrift_service.py`.

## Change Classifications

Every detected clause comparison produces one of:
- `ADDED`: New clause in target version not matching any base clause.
- `REMOVED`: Base clause omitted in target version.
- `MODIFIED`: Matching clause with changed wording, monetary threshold, date, or condition.
- `UNCHANGED`: Identical normalized text and clause number.
- `RENUMBERED`: Near-identical text (`SequenceMatcher >= 0.92`) with a different `clause_number`.
- `AMBIGUOUS`: Uncertain extraction, ambiguous multi-candidate mapping, or unclear amendment precedence.

## Stale-Decision Detection & Re-evaluation

When a `MODIFIED`, `REMOVED`, `ADDED`, or `AMBIGUOUS` change affects a linked `TenderRequirement`:
1. The existing `ComplianceDecision` is flagged with `STALE_BY_CLAUSEDRIFT` (`stale_decision_flagged = True`) without deleting it.
2. Triggering `POST /api/v1/clausedrift/diffs/{diff_id}/reevaluate` marks the old `ComplianceDecision` as `is_current = False`, creates a new `ComplianceDecision` linked via `previous_decision_id`, and invokes `run_reliability_validation`.
3. Stale `ACCEPT` decisions are never silently retained after a material amendment.

