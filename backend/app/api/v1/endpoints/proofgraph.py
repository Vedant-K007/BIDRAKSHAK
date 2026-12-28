"""ProofGraph API endpoints: build, query, search, and inspect evidence traceability graphs."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.analysis import Analysis
from app.models.proofgraph_edge import ProofGraphEdge
from app.models.proofgraph_node import ProofGraphNode
from app.models.user import User
from app.schemas.proofgraph import (
    ProofGraphEdgeResponse,
    ProofGraphNodeResponse,
    ProofGraphResponse,
)
from app.services.proofgraph_service import build_or_refresh_proofgraph, get_proofgraph

router = APIRouter(tags=["ProofGraph"])


async def _get_owned_analysis(db: AsyncSession, analysis_id: uuid.UUID, user: User) -> Analysis:
    analysis = (await db.execute(select(Analysis).where(Analysis.id == analysis_id))).scalar_one_or_none()
    if analysis is None:
        raise AppHTTPException(status_code=404, detail="Analysis not found.", error_code="ANALYSIS_NOT_FOUND")
    if analysis.user_id != user.id:
        raise AppHTTPException(status_code=403, detail="Not authorized for this analysis.", error_code="FORBIDDEN")
    return analysis


@router.post(
    "/analyses/{analysis_id}/proofgraph/build",
    response_model=ProofGraphResponse,
    summary="Build or refresh ProofGraph from persisted records",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def build_proofgraph_endpoint(
    analysis_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await build_or_refresh_proofgraph(db, analysis_id=analysis_id, user_id=current_user.id)


@router.get(
    "/analyses/{analysis_id}/proofgraph",
    response_model=ProofGraphResponse,
    summary="Retrieve ProofGraph for an analysis with optional filters",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_analysis_proofgraph_endpoint(
    analysis_id: uuid.UUID,
    node_type: str | None = Query(default=None),
    relationship_type: str | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await get_proofgraph(
        db,
        analysis_id=analysis_id,
        node_type=node_type,
        relationship_type=relationship_type,
        search=search,
    )


@router.get(
    "/analyses/{analysis_id}/proofgraph/requirements/{requirement_id}",
    response_model=ProofGraphResponse,
    summary="Retrieve requirement-specific ProofGraph neighborhood",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_requirement_proofgraph_endpoint(
    analysis_id: uuid.UUID,
    requirement_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await get_proofgraph(db, analysis_id=analysis_id, focus_record_id=requirement_id)


@router.get(
    "/analyses/{analysis_id}/proofgraph/evidence/{evidence_id}",
    response_model=ProofGraphResponse,
    summary="Retrieve evidence-specific ProofGraph neighborhood",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_evidence_proofgraph_endpoint(
    analysis_id: uuid.UUID,
    evidence_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await get_proofgraph(db, analysis_id=analysis_id, focus_record_id=evidence_id)


@router.get(
    "/analyses/{analysis_id}/proofgraph/decisions/{decision_id}",
    response_model=ProofGraphResponse,
    summary="Retrieve decision-specific ProofGraph neighborhood",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_decision_proofgraph_endpoint(
    analysis_id: uuid.UUID,
    decision_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphResponse:
    await _get_owned_analysis(db, analysis_id, current_user)
    return await get_proofgraph(db, analysis_id=analysis_id, focus_record_id=decision_id)


@router.get(
    "/proofgraph/nodes/{node_id}",
    response_model=ProofGraphNodeResponse,
    summary="Inspect a single ProofGraph node",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_node_detail_endpoint(
    node_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphNodeResponse:
    node = (await db.execute(select(ProofGraphNode).where(ProofGraphNode.id == node_id))).scalar_one_or_none()
    if node is None:
        raise AppHTTPException(status_code=404, detail="Graph node not found.", error_code="NODE_NOT_FOUND")
    await _get_owned_analysis(db, node.analysis_id, current_user)
    return ProofGraphNodeResponse.model_validate(node)


@router.get(
    "/proofgraph/edges/{edge_id}",
    response_model=ProofGraphEdgeResponse,
    summary="Inspect a single ProofGraph edge",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_edge_detail_endpoint(
    edge_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProofGraphEdgeResponse:
    edge = (await db.execute(select(ProofGraphEdge).where(ProofGraphEdge.id == edge_id))).scalar_one_or_none()
    if edge is None:
        raise AppHTTPException(status_code=404, detail="Graph edge not found.", error_code="EDGE_NOT_FOUND")
    await _get_owned_analysis(db, edge.analysis_id, current_user)
    return ProofGraphEdgeResponse.model_validate(edge)
