"""API v1 router aggregating all backend endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    analyses,
    auth,
    clausedrift,
    compliance,
    contradictions,
    dashboard,
    documents,
    extraction,
    jobs,
    knockout,
    prebid,
    proofgraph,
    reliability,
    reports,
    similar_work,
    system,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(analyses.router)
api_router.include_router(documents.router)
api_router.include_router(jobs.router)
api_router.include_router(extraction.router)
api_router.include_router(compliance.router)
api_router.include_router(reliability.router)
api_router.include_router(clausedrift.router)
api_router.include_router(proofgraph.router)
api_router.include_router(similar_work.router)
api_router.include_router(knockout.router)
api_router.include_router(contradictions.router)
api_router.include_router(prebid.router)
api_router.include_router(reports.router)
api_router.include_router(dashboard.router)
api_router.include_router(system.router)
