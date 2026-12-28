# Final Architecture — BidRakshak AI

## System Overview

```mermaid
flowchart LR
  UI["React + TypeScript + Vite (14 Pages)"] -->|REST + JWT| API["FastAPI Backend (/api/v1)"]
  API --> DB["PostgreSQL / SQLite (SQLAlchemy 2.x + Alembic 0001..0008)"]
  API --> Store["Local / Volume Storage (PDFs, Page Images, Raw Outputs, Reports)"]
  API --> Proc["PyMuPDF + OpenCV Processor"]
  API --> Patram["Patram 1.5 Service (bharatgenai/Patram1.5-7B + Synthetic Fixture Mode)"]
  API --> Engines["Compliance + Zero Silent Errors + ClauseDrift + ProofGraph + Similar-Work + Knockout + Contradiction + Pre-Bid + Reports"]
```

## Key Subsystems
- **Frontend (`frontend/src/`)**: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Axios, React Router.
- **Backend (`backend/app/`)**: FastAPI async endpoints, SQLAlchemy 2.x ORM, Alembic migrations `0001`–`0008`, ReportLab PDF generator, formula-safe CSV exporter.
- **Patram Integration (`backend/app/services/patram_service.py` & `src/bidrakshak/`)**: Supports `transformers` / `vllm` for `bharatgenai/Patram1.5-7B` and explicitly labelled `SYNTHETIC_FIXTURE` mode when GPU/HF access is unavailable.

