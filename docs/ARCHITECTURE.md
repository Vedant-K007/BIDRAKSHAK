# BidRakshak AI — Target Full-Stack Architecture (`docs/ARCHITECTURE.md`)

## 1. System Overview

BidRakshak AI is transitioning to a decoupled **React + FastAPI + PostgreSQL** architecture while preserving all verified domain logic in `backend/app/`.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    FRONTEND (frontend/ — React + Vite)                  │
│  TypeScript · Tailwind CSS · shadcn/ui · React Router · TanStack Query  │
│  Axios · Recharts · React Hook Form · Zod                               │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ HTTPS / REST JSON (`/api/v1/...`)
                                    │ JWT Bearer Auth
┌───────────────────────────────────▼─────────────────────────────────────┐
│                  BACKEND (backend/app/ — FastAPI)                       │
│  api/v1/endpoints/  ·  core/ (config, security, logging, errors)        │
│  schemas/ (Pydantic) ·  services/ (orchestration, background jobs)      │
│                                                                         │
│  Reusable Domain Modules:                                               │
│  ├─ patram/            (bharatgenai/Patram1.5-7B Transformers & vLLM)   │
│  ├─ ingestion/         (PyMuPDF PDF-to-PNG rendering)                   │
│  ├─ extraction/        (6-category schemas, currency/date normalizers)  │
│  ├─ reliability/       (Zero Silent Errors, disagreement, re-read)      │
│  ├─ evidence/          (ProofGraph 5-stage traceability & classifier)   │
│  ├─ clausedrift/       (Corrigendum diff & stale-ACCEPT prevention)     │
│  ├─ similar_work/      (Experience qualification & aggregation rules)   │
│  ├─ risk_intelligence/ (Pre-Bid, Contradiction, Expiry, EMD, OpenCV)    │
│  └─ reporting/         (Markdown & JSON Tender Readiness Reports)       │
└──────────────┬───────────────────────────────────────┬──────────────────┘
               │ SQLAlchemy 2.0 + Alembic              │ Local / Object FS
┌──────────────▼──────────────┐          ┌─────────────▼──────────────────┐
│  PostgreSQL 17 Database     │          │  storage/                      │
│  (18 relational tables)     │          │  uploads/ · page_images/       │
└─────────────────────────────┘          │  raw_outputs/ · reports/       │
                                         └────────────────────────────────┘
```

## 2. Module Boundaries & Responsibilities

- **`frontend/`**: Pure presentation, routing, form validation (Zod), API state (TanStack Query), PDF page viewer, and interactive evidence inspection. Zero business logic or hardcoded analysis data.
- **`backend/app/api/v1/`**: Versioned REST controllers, JWT auth dependencies, request/response validation, and HTTP status mapping.
- **`backend/app/services/`**: Application-layer orchestration, background job runner, and transaction boundaries bridging HTTP endpoints to domain engines and PostgreSQL models.
- **`backend/app/database/` & `backend/app/models/`**: SQLAlchemy engine/session management, Alembic migrations, and relational ORM models.
- **`backend/app/patram/`**: Isolated from API startup so missing GPU/`HF_TOKEN` never crashes FastAPI; exposes explicit states (`PATRAM_CONNECTED`, `PATRAM_LOADING`, `PATRAM_UNAVAILABLE`, `SYNTHETIC_FIXTURE_MODE`, `INFERENCE_FAILED`).
