# Amendment Precedence Workflow

## Policy

BidRakshak AI never assumes that the newest uploaded document automatically overrides every earlier clause.

## Precedence States

- `ESTABLISHED` / `CLEAR`: Target version explicitly links to `previous_version_id` without contradictory supersession instructions.
- `AMBIGUOUS`: Target corrigendum/amendment lacks `previous_version_id` or contains ambiguous/contradictory supersession language (`unclear`, `ambiguous`, `contradict`, `conflict`).
- `RESOLVED`: Human reviewer explicitly resolves precedence via `POST /api/v1/clausedrift/diffs/{diff_id}/resolve-precedence` with a mandatory `reviewer_note`, recorded in `AuditEvent` (`CLAUSEDRIFT_PRECEDENCE_RESOLVED`).

