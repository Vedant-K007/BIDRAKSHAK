"""BidRakshak AI FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path
import sys

# Ensure backend/app is on sys.path for bare module imports (e.g., risk_intelligence, reliability)
_APP_DIR = str(Path(__file__).resolve().parent)
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger
from app.database.bootstrap_demo import ensure_serverless_bootstrapped


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.getenv("VERCEL") == "1" or os.getenv("AUTO_SEED_DEMO") == "1":
        await ensure_serverless_bootstrapped()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BidRakshak AI API",
        version="0.2.0",
        description=(
            "Evidence-backed Tender Compliance & Rejection Risk Analyzer for Indian MSMEs "
            "(BharatGen Patram 1.5 — Track 3: Zero Silent Errors)."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def _serverless_bootstrap_guard(request: Request, call_next):
        if os.getenv("VERCEL") == "1" or os.getenv("AUTO_SEED_DEMO") == "1":
            await ensure_serverless_bootstrapped()
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.include_router(api_router)
    logger.info("BidRakshak AI FastAPI app initialized (env=%s).", settings.environment)
    return app


app = create_app()

