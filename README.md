# BidRakshak AI — Evidence-Backed Tender Compliance & Rejection Risk Analyzer

**BharatGen Patram Innovision Hackathon — Track 3: Zero Silent Errors**

> *"Tell an Indian MSME what could get its bid rejected, prove it from the page, and say what to do before the deadline."*

## Core Features
- **Document Ingestion & Processing**: Validated PDF uploads, SHA-256 deduplication, PyMuPDF page rendering, OpenCV quality & prompt-injection warnings.
- **Patram 1.5 Integration (`bharatgenai/Patram1.5-7B`)**: Page-image document reading with raw output preservation and explicitly labelled `SYNTHETIC_FIXTURE` fallback when GPU/HF access is unavailable.
- **Zero Silent Errors Reliability Engine**: Enforces `ACCEPT | SEND_FOR_REVIEW | ABSTAIN` — blocks unsupported `ACCEPT`s, checks page bounds, expiry, contradictions, and stale decisions.
- **ClauseDrift & ProofGraph**: Corrigendum version tracking, stale-decision re-evaluation, and end-to-end evidence traceability graphs.
- **Similar-Work Solver, Knockout-First Screening & Contradiction Radar**: Tender-specific experience qualification, P1–P9 disqualifier prioritization, and cross-document conflict detection.
- **Pre-Bid Query Generator & Actionable Reporting**: Grounded clarification questions, versioned ReportLab PDF reports, and formula-safe CSV exports.

## Architecture & Stack
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Axios, React Router.
- **Backend**: Python 3.10+, FastAPI, SQLAlchemy 2.x, Alembic (`0001`–`0008`), PostgreSQL / SQLite, PyMuPDF, OpenCV, ReportLab.

## Quick Start (Windows PowerShell / Linux)

### 1. Backend
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1   # Linux: source backend/.venv/bin/activate
pip install -r backend\requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --app-dir backend --reload
```

### 2. Frontend
```powershell
Set-Location frontend
npm install
npm run dev
```

### 3. Docker Compose (PostgreSQL + Backend)
```powershell
docker compose up --build
```

## Running Tests & Evaluation
```powershell
# Backend tests (all milestones)
pytest backend/tests

# Frontend typecheck, unit tests & production build
Set-Location frontend; npm run typecheck; npm test; npm run build

# Reproducible benchmark (10 held-out synthetic cases)
python eval.py
```

## Known Limitations
- Live `bharatgenai/Patram1.5-7B` execution reads page images directly (English and mixed-language pages) without a separate OCR step; full BF16 weights require a **20 GB+ GPU** running with **Transformers** or **vLLM** and a Hugging Face `HF_TOKEN` (Tracks 2–4; Track 1 uses the BharatGen Playground). On CPU-only or 6 GB local GPUs, the system reports Patram as unavailable and provides explicitly labelled `SYNTHETIC_FIXTURE` mode for testing.
- BidRakshak AI is decision-support software, not legal advice or a guarantee of bid acceptance.
