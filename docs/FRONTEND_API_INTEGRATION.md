# BidRakshak AI — Frontend API Integration (`docs/FRONTEND_API_INTEGRATION.md`)

**Base URL:** `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1` in `frontend/.env.example`)

## Integrated Milestone 2 Endpoints
- `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` -> `AuthContext.tsx`
- `GET /users/profile`, `PUT /users/profile` -> `Settings.tsx`
- `POST /analyses`, `GET /analyses`, `GET /analyses/{id}`, `DELETE /analyses/{id}`, `GET /analyses/{id}/documents` -> `Dashboard.tsx`, `NewAnalysis.tsx`, `MyAnalyses.tsx`, `AnalysisWorkspace.tsx`
- `GET /system/readiness`, `GET /system/model-status` -> `AppShell.tsx`, `Dashboard.tsx`, `Settings.tsx`

## Planned Endpoints (Milestones 4–9)
- Processing jobs, Patram extraction, Compliance Matrix, ProofGraph, ClauseDrift, Similar-Work Solver, Contradiction Radar, Pre-Bid Queries, and Reports are represented as honest UI foundations (`ModuleFoundationBanner`) with zero fabricated data.

