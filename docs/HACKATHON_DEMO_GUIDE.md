# Three-Minute Hackathon Demo Guide — BidRakshak AI

## Pre-Demo Startup
1. Backend: `uvicorn app.main:app --app-dir d:\BIDRAKSHAK\backend --reload`
2. Frontend: `Set-Location d:\BIDRAKSHAK\frontend; npm run dev`

## Demo Flow (3 Minutes)
- **0:00–0:20 (Problem)**: Explain why MSMEs lose bids to silent technical disqualifications and missed corrigenda.
- **0:20–0:45 (Upload)**: Register/login, create an analysis, and upload the tender PDF, corrigendum, and bidder documents.
- **0:45–1:10 (Patram Intelligence)**: Trigger extraction (clearly noting `SYNTHETIC_FIXTURE` mode if running without GPU/`HF_TOKEN`) and show extracted requirements with page numbers.
- **1:10–1:40 (Zero Silent Errors)**: Open **Compliance Matrix** and **Reliability** (`/reliability`) to show `ACCEPT`, `SEND_FOR_REVIEW`, and `ABSTAIN`, plus blocked unsupported `ACCEPT`s.
- **1:40–2:05 (ClauseDrift & ProofGraph)**: Open **ClauseDrift** (`/clausedrift`) to show a modified turnover threshold flagging a stale decision, then **ProofGraph** (`/proofgraph`) to trace requirement → evidence → decision.
- **2:05–2:30 (Risk Intelligence)**: Show **Knockout Screening**, **Similar-Work Solver**, and **Contradiction Radar**.
- **2:30–2:50 (Pre-Bid Queries)**: Show **Pre-Bid Queries** (`/prebid`) with grounded source page links and approval workflow.
- **2:50–3:00 (Reporting)**: Open **Reports** (`/reports`), generate a versioned PDF report, and download the PDF and formula-safe CSV.

