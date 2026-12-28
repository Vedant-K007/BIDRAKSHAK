# Tender Extraction Engine (`docs/TENDER_EXTRACTION.md`)

- **Categories:** `TENDER_INFO`, `FINANCIAL_ELIGIBILITY`, `EMD_SECURITY`, `EXPERIENCE_ELIGIBILITY`, `MANDATORY_DOCUMENTS`, `TECHNICAL_OPERATIONAL`, `LEGAL_ADMINISTRATIVE`.
- **Statuses:** `EXTRACTED`, `NOT_FOUND`, `AMBIGUOUS`, `UNREADABLE`, `NEEDS_REVIEW`.
- **Validation:** Rejects values lacking verbatim `source_text`, flags cross-page conflicts as `AMBIGUOUS`, normalizes Indian currency & dates separately while preserving original text, and allows manual review flagging without overwriting raw outputs.

