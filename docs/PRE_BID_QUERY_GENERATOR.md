# Pre-Bid Query Generator — BidRakshak AI

## Overview

`backend/app/services/prebid_service.py` generates grounded clarification questions strictly from ambiguous, inferred, or review-flagged `TenderRequirement`, `ComplianceDecision`, and `ClauseDiff` records.

## Grounding & Hallucination Prevention

- **Exact Source References**: Preserves `exact_clause`, `source_document`, and `source_page`. If source references are missing, sets `review_status = "NEEDS_REVIEW"` instead of fabricating a clause.
- **No Hallucinated Deadlines**: `official_query_deadline` is populated only when an explicit clarification/pre-bid deadline `TenderRequirement` exists (`EXTRACTED`).
- **Duplicate Prevention**: Deduplicates by `(requirement_id, issue_category)`.
- **No External Auto-Submission**: Users manage `DRAFT -> APPROVED / REJECTED -> SUBMITTED -> RESPONSE_RECEIVED / RESOLVED` manually; BidRakshak AI never submits queries to external portals.

## Clarification Response Processing

`POST /api/v1/pre-bid-queries/{query_id}/responses` records `PreBidQueryResponseRecord` and triggers `run_reliability_validation` while preserving historical decisions.

