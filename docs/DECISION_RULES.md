# Decision Rules (`docs/DECISION_RULES.md`)

- **`ACCEPT`**: Tender requirement is `EXTRACTED`, relevant supporting evidence is verified, and all specialized validator rules pass.
- **`SEND_FOR_REVIEW`**: Evidence exists but is expired, below threshold, mismatched in financial years, ambiguous, or requires human confirmation.
- **`ABSTAIN`**: Tender requirement is `NOT_FOUND`/`UNREADABLE`, or required supporting evidence is missing/unparseable.
- **Non-Overwrite Guarantee:** Manual reviews and re-analyses mark prior decisions `is_current=False` and record `AuditEvent` entries.

