# BidRakshak AI — Two-Page Hackathon Technical Write-Up

## Page 1: Problem & Innovation

Indian MSMEs frequently lose public procurement bids not because they lack capability, but due to technical disqualifications: overlooked clauses, missed corrigenda, expired certificates, mismatched registration details across documents, or misinterpreting whether similar-work values can be aggregated.

Generic LLM summarizers worsen this risk by hallucinating requirements or silently returning confident "compliant" answers when evidence is missing.

**BidRakshak AI** (Track 3 — Zero Silent Errors) solves this with one core promise:
> *"Tell an Indian MSME what could get its bid rejected, prove it from the page, and say what to do before the deadline."*

## Page 2: Technology & Impact

- **Patram 1.5 Centrality**: Designed around `bharatgenai/Patram1.5-7B` for page-image reading with raw output preservation and explicit model-unavailable disclosure (`SYNTHETIC_FIXTURE` mode strictly labelled when GPU/HF access is absent).
- **Zero Silent Errors Reliability Engine**: Independently audits every decision (`ACCEPT | SEND_FOR_REVIEW | ABSTAIN`), blocking unsupported `ACCEPT` decisions and recording standardized reason codes.
- **ClauseDrift & ProofGraph**: Tracks tender amendments across versions, flags stale compliance decisions, and links every decision to exact document pages via a persisted graph.
- **Similar-Work Solver, Knockout Screening, Contradiction Radar, Pre-Bid Queries & Reporting**: Evaluates experience without assuming aggregation, prioritizes disqualifiers, filters harmless formatting differences from real conflicts, drafts grounded clarification questions, and exports versioned ReportLab PDFs and formula-safe CSVs.
- **Evaluation**: On our 10-case held-out synthetic benchmark (`eval.py`), `full_bidrakshak` reduced unsupported `ACCEPT` decisions from `2` (`patram_alone`) to `0` and stale post-amendment `ACCEPT`s from `2` to `0`.

