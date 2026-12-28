# BidRakshak AI Evaluation Dataset (Synthetic & Explicitly Labelled)

This directory contains **synthetic** tender compliance test cases with reviewed ground-truth labels.
None of these files contain real Aadhaar, PAN, bank, or sensitive personal data.

## Splits
- `calibration_cases.json`: 2 calibration cases used during rule development.
- `test_cases.json`: 10 held-out test cases covering clear requirements, ambiguity, missing clauses, corrigenda, conflicting amendments, unreadable pages, missing certificates, contradictory documents, experience edge cases, and document-embedded prompt injection.

