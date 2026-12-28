"""BidRakshak AI FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import logger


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
    )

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

