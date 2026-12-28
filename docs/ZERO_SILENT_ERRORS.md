# Zero Silent Errors Policy — BidRakshak AI

## Core Principle

**No unsupported ACCEPT. No hidden uncertainty. No silent failure.**

Every compliance decision produced by BidRakshak AI must be exactly one of:

- `ACCEPT`
- `SEND_FOR_REVIEW`
- `ABSTAIN`

## Decision Semantics

### `ACCEPT`
Permitted **only** when:
1. The tender requirement exists and has a valid source document, valid page number, and non-empty `source_text`.
2. The requirement is explicitly stated (`is_inferred == False` and `extraction_status` is not `AMBIGUOUS` or `NOT_FOUND`).
3. Supporting bidder evidence exists, belongs to the same analysis, has a valid source page, and has non-empty `source_text` or `field_value`.
4. No unresolved cross-document contradiction affects the requirement.
5. No referenced certificate is expired relative to the tender/current date.
6. The decision is not stale due to a newer corrigendum or updated requirement.
7. No unreadable document pages or failed model inference outputs compromise the analysis.

### `SEND_FOR_REVIEW`
Assigned when:
- Evidence exists but requires human interpretation or authentication.
- The tender clause is inferred or marked `AMBIGUOUS`.
- Cross-document contradictions exist (e.g., conflicting `business_name` or `gstin`).
- A newer corrigendum or requirement update has made a prior decision stale.

### `ABSTAIN`
Assigned when:
- Required supporting evidence is missing or empty.
- Source page references are missing or out-of-bounds.
- Referenced certificates are expired.
- Unreadable pages or model inference failures prevent a defensible determination.

## Non-Negotiable Safeguards

- The reliability engine **never** upgrades `ABSTAIN` or `SEND_FOR_REVIEW` to `ACCEPT`.
- Model confidence scores alone **never** authorize `ACCEPT`.
- Human overrides are recorded separately in `ReliabilityValidationRecord` (`human_override_decision`, `human_override_reason`) without overwriting the system-validated decision.

