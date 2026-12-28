# Tender Document Versioning

## Data Model (`TenderVersion` & `TenderClause`)

- **Model**: `backend/app/models/tender_version.py`, `backend/app/models/tender_clause.py`
- **Migration**: `backend/alembic/versions/0006_milestone8_clausedrift_proofgraph.py`

### Supported Version Types
- `ORIGINAL_TENDER`
- `CORRIGENDUM`
- `AMENDMENT`
- `REVISED_SCHEDULE`
- `CLARIFICATION`

### Immutability Guarantees
- Every version links to an uploaded `Document` (`document_id`, `source_filename`, `document_hash`, `page_count`).
- Original tender PDFs and their `TenderClause.original_text` values are never overwritten by corrigenda.
- Normalization (`normalized_text`) is stored separately for comparison only.

