# Contradiction Detection Rules

## Normalization (`_normalize_value` in `contradiction_service.py`)

- `gstin` and `registration_number`: Lowercased with spaces, hyphens, and underscores stripped.
- `business_name`: Lowercased, punctuation (`.`, `,`) removed, whitespace collapsed, `private limited` normalized to `pvt ltd`.
- Other fields: Lowercased with collapsed whitespace.

Harmless formatting variations (e.g., `"Alpha Tech Pvt. Ltd."` vs `"alpha tech private limited"`) do **not** trigger false contradictions.

## Classifications & Severities

- `IDENTITY_MISMATCH` (`business_name`, `gstin`, `registration_number` -> `CRITICAL`; `address` -> `MEDIUM`)
- `FINANCIAL_MISMATCH` (`annual_turnover`, `contract_value` -> `HIGH`)
- `DATE_CONFLICT` (`expiry_date`, `completion_date`, `incorporation_date` -> `HIGH`)
- `PROJECT_DETAIL_MISMATCH` (`MEDIUM`)

