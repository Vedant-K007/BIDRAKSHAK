# Experience Evaluation Rules

1. **Completion Status**: Projects must be `COMPLETED` unless the tender explicitly allows `ongoing` work. `UNKNOWN` status routes to `INSUFFICIENT_EVIDENCE`.
2. **Supporting References**: Both `work_order_ref` (or `work_order_number`) and `completion_cert_ref` (for completed projects) are checked. Missing references yield `INSUFFICIENT_EVIDENCE`.
3. **Value Threshold & No Assumed Aggregation**: Each project is compared individually against `min_value_inr`. Multiple projects are **never** aggregated unless the tender text explicitly contains `aggregat`, `combined`, or `sum of`.
4. **Experience Window**: If the tender specifies `last N years`, `completion_date_raw` is checked against `current_year - N`.
5. **Client Category**: If the tender requires `Government` or `PSU`, non-government projects are `NOT_QUALIFIED`; unknown client categories route to `SEND_FOR_REVIEW`.
6. **Scope Similarity**: Token overlap (`_tokens`) between tender scope keywords and `project_description`:
   - `>= 0.35`: `RELEVANT`
   - `0.15 .. 0.35`: `AMBIGUOUS` → `SEND_FOR_REVIEW`
   - `< 0.15`: `MISMATCH` → `NOT_QUALIFIED`
   Similarity scores alone never establish eligibility.

