"""Pre-Bid Query Generator API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.analyses import _get_owned_analysis
from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.audit_event import AuditEvent
from app.models.prebid_query import PreBidQuery
from app.models.prebid_query_response import PreBidQueryResponseRecord
from app.models.user import User
from app.schemas.prebid import (
    ClarificationResponseItem,
    PreBidQueryResponse,
    RecordClarificationResponseRequest,
    UpdatePreBidQueryRequest,
)
from app.services.prebid_service import (
    generate_prebid_queries,
    record_clarification_response,
    transition_query_status,
)

router = APIRouter(tags=["Pre-Bid Queries"])


async def _get_owned_query(db: AsyncSession, query_id: uuid.UUID, user: User) -> PreBidQuery:
    q = (await db.execute(select(PreBidQuery).where(PreBidQuery.id == query_id))).scalar_one_or_none()
    if q is None:
        raise AppHTTPException(status_code=404, detail="Pre-bid query not found.", error_code="QUERY_NOT_FOUND")
    await _get_owned_analysis(db, q.analysis_id, user)
    return q


@router.get(
    "/analyses/{analysis_id}/pre-bid-queries",
    response_model=list[PreBidQueryResponse],
    summary="List pre-bid clarification queries for an analysis",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def list_prebid_queries(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PreBidQueryResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = (
        await db.execute(
            select(PreBidQuery)
            .where(PreBidQuery.analysis_id == analysis_id)
            .order_by(PreBidQuery.created_at.desc())
        )
    ).scalars().all()
    return [PreBidQueryResponse.model_validate(r) for r in rows]


@router.post(
    "/analyses/{analysis_id}/pre-bid-queries/generate",
    response_model=list[PreBidQueryResponse],
    summary="Generate grounded pre-bid clarification queries from ambiguous clauses",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def generate_prebid_queries_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PreBidQueryResponse]:
    await _get_owned_analysis(db, analysis_id, current_user)
    rows = await generate_prebid_queries(db, analysis_id=analysis_id, user_id=current_user.id)
    return [PreBidQueryResponse.model_validate(r) for r in rows]


@router.get(
    "/pre-bid-queries/{query_id}",
    response_model=PreBidQueryResponse,
    summary="Get a single pre-bid query",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_prebid_query(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    q = await _get_owned_query(db, query_id, current_user)
    return PreBidQueryResponse.model_validate(q)


@router.patch(
    "/pre-bid-queries/{query_id}",
    response_model=PreBidQueryResponse,
    summary="Edit a pre-bid clarification question",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def update_prebid_query(
    query_id: uuid.UUID,
    payload: UpdatePreBidQueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    q = await _get_owned_query(db, query_id, current_user)
    q.edited_question = payload.edited_question
    if payload.ambiguity_summary is not None:
        q.ambiguity_summary = payload.ambiguity_summary
    db.add(
        AuditEvent(
            user_id=current_user.id,
            analysis_id=q.analysis_id,
            event_type="PREBID_QUERY_EDITED",
            details={"query_id": str(q.id)},
        )
    )
    await db.commit()
    await db.refresh(q)
    return PreBidQueryResponse.model_validate(q)


@router.post("/pre-bid-queries/{query_id}/approve", response_model=PreBidQueryResponse)
async def approve_prebid_query(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    await _get_owned_query(db, query_id, current_user)
    q = await transition_query_status(
        db, query_id=query_id, user_id=current_user.id, new_status="APPROVED", event_type="PREBID_QUERY_APPROVED"
    )
    return PreBidQueryResponse.model_validate(q)


@router.post("/pre-bid-queries/{query_id}/reject", response_model=PreBidQueryResponse)
async def reject_prebid_query(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    await _get_owned_query(db, query_id, current_user)
    q = await transition_query_status(
        db, query_id=query_id, user_id=current_user.id, new_status="REJECTED", event_type="PREBID_QUERY_REJECTED"
    )
    return PreBidQueryResponse.model_validate(q)


@router.post("/pre-bid-queries/{query_id}/mark-submitted", response_model=PreBidQueryResponse)
async def mark_submitted_prebid_query(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    await _get_owned_query(db, query_id, current_user)
    q = await transition_query_status(
        db, query_id=query_id, user_id=current_user.id, new_status="SUBMITTED", event_type="PREBID_QUERY_SUBMITTED"
    )
    return PreBidQueryResponse.model_validate(q)


@router.post("/pre-bid-queries/{query_id}/resolve", response_model=PreBidQueryResponse)
async def resolve_prebid_query(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreBidQueryResponse:
    await _get_owned_query(db, query_id, current_user)
    q = await transition_query_status(
        db, query_id=query_id, user_id=current_user.id, new_status="RESOLVED", event_type="PREBID_QUERY_RESOLVED"
    )
    return PreBidQueryResponse.model_validate(q)


@router.post("/pre-bid-queries/{query_id}/responses", response_model=ClarificationResponseItem)
async def record_query_response_endpoint(
    query_id: uuid.UUID,
    payload: RecordClarificationResponseRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClarificationResponseItem:
    await _get_owned_query(db, query_id, current_user)
    rec = await record_clarification_response(
        db,
        query_id=query_id,
        user_id=current_user.id,
        response_text=payload.response_text,
        response_source=payload.response_source,
        response_date_raw=payload.response_date_raw,
        resolves_ambiguity=payload.resolves_ambiguity,
    )
    return ClarificationResponseItem.model_validate(rec)


@router.get("/pre-bid-queries/{query_id}/responses", response_model=list[ClarificationResponseItem])
async def list_query_responses_endpoint(
    query_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClarificationResponseItem]:
    await _get_owned_query(db, query_id, current_user)
    rows = (
        await db.execute(
            select(PreBidQueryResponseRecord)
            .where(PreBidQueryResponseRecord.query_id == query_id)
            .order_by(PreBidQueryResponseRecord.created_at.desc())
        )
    ).scalars().all()
    return [ClarificationResponseItem.model_validate(r) for r in rows]

