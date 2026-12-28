# Human Review & Override Workflow

## Resolving Reliability Findings

1. Navigate to **Reliability** (`/reliability`) in the BidRakshak AI sidebar.
2. Select the target analysis and click **Run Reliability Validation**.
3. Filter findings by `severity` (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`) or `resolution_status` (`OPEN`, `RESOLVED`).
4. Click **Resolve** on an open finding, enter a factual `resolution_note` (minimum 2 characters), and save.
   - Backend endpoint: `POST /api/v1/reliability/findings/{finding_id}/resolve`
   - Records `resolved_by_user_id`, `resolved_at`, `resolution_note`, and an `AuditEvent` (`RELIABILITY_FINDING_RESOLVED`).

## Recording Human Decision Overrides

1. In the **Decision Provenance & Human Review Overrides** table, inspect:
   - Tender clause & page
   - Supporting document & page
   - `proposed_decision` → `validated_decision` (and any `downgrade_reason`)
   - `failed_checks` and `rule_version`
2. Click **Override** on a decision, choose `ACCEPT`, `SEND_FOR_REVIEW`, or `ABSTAIN`, and provide a mandatory `override_reason` (minimum 3 characters).
   - Backend endpoint: `POST /api/v1/reliability/decisions/{decision_id}/override`
   - **Audit Integrity**: `validated_decision` (the system's Zero Silent Errors decision) is **never overwritten**. The human decision is stored in `human_override_decision`, `human_override_reason`, `human_override_by_user_id`, and `human_override_at`, alongside an `AuditEvent` (`RELIABILITY_DECISION_OVERRIDDEN`).

