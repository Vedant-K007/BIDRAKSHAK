# Final Execution Plan — BidRakshak AI (Track 3: Zero Silent Errors)

## Step 0: Repository Audit Summary
- **Backend (`backend/app/`)**: FastAPI + SQLAlchemy 2.x + Alembic (`0001`–`0008`). Endpoints implemented for Auth, Profile, Analyses, Documents, Jobs, Extraction, Compliance, Reliability, ClauseDrift, ProofGraph, Similar-Work, Knockout, Contradictions, Pre-Bid Queries, Reports/Exports, Dashboard, and System/Model Status. `pytest backend/tests` -> 15/15 tests pass.
- **Frontend (`frontend/src/`)**: React 18 + TypeScript + Vite + Tailwind CSS. Public Landing Page (`/home`) and 14 authenticated pages implemented. `npm run typecheck`, `npm test` (16/16), and `npm run build` pass.
- **Patram 1.5 Integration (`src/patram/`, `backend/app/services/patram_service.py`)**: Official `bharatgenai/Patram1.5-7B` integration via `AutoProcessor` / `AutoModelForImageTextToText` (`transformers`) and OpenAI-compatible `vllm` client, with explicit failure capture and `SYNTHETIC_FIXTURE` mode isolated from real inference.

## Planned Commands & Verification Criteria

| Step | Command | Expected Output / Gate |
|---|---|---|
| Step 1.1 (Environment) | `python scripts/check_environment.py` | Records Python, PyTorch, Transformers, CUDA, GPU VRAM, RAM, HF token, and cache status. |
| Step 1.2 (Real Inference) | `python scripts/run_patram_test.py --page 1` | Renders page 1 of `fixtures/synthetic_tender_sample.pdf`, invokes `bharatgenai/Patram1.5-7B`, and writes raw output + SHA-256. **HARD GATE**: If Patram fails to load/execute, stop immediately and report exact error and blocker. |
| Steps 2–11 | Contingent on Step 1 passing | End-to-end flow, Stale-Truth 3-way evaluation, Reliability gate evaluation, 3 robustness tests, and final submission artifacts. |

