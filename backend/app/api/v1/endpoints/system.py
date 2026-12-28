"""System health, database readiness, and Patram 1.5 model status endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import ErrorResponse
from app.database.session import check_db_connection
from app.schemas.system import HealthResponse, ModelStatusResponse, ReadinessResponse
from app.services.system_service import get_actual_patram_status

router = APIRouter(prefix="/system", tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness check for the FastAPI application",
)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", environment=settings.environment)


@router.get(
    "/readiness",
    response_model=ReadinessResponse,
    summary="Readiness check verifying live database connectivity",
    responses={503: {"model": ErrorResponse}},
)
async def readiness() -> ReadinessResponse | JSONResponse:
    ok, err = await check_db_connection()
    payload = ReadinessResponse(
        status="ready" if ok else "not_ready",
        database_connected=ok,
        database_error=err,
    )
    if not ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )
    return payload


@router.get(
    "/model-status",
    response_model=ModelStatusResponse,
    summary="Report actual bharatgenai/Patram1.5-7B availability status",
)
async def model_status() -> ModelStatusResponse:
    return get_actual_patram_status()

