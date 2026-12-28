"""Pydantic schemas for Milestone 8 ProofGraph."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProofGraphNodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    node_type: str
    record_id: uuid.UUID
    label: str
    source_document_id: uuid.UUID | None = None
    source_document_name: str | None = None
    page_number: int | None = None
    status: str
    metadata_json: dict
    created_at: datetime


class ProofGraphEdgeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    analysis_id: uuid.UUID
    source_node_id: uuid.UUID
    target_node_id: uuid.UUID
    relationship_type: str
    supporting_reference: str | None = None
    created_at: datetime


class ProofGraphResponse(BaseModel):
    analysis_id: uuid.UUID
    nodes: list[ProofGraphNodeResponse]
    edges: list[ProofGraphEdgeResponse]
    node_count: int
    edge_count: int
    node_counts_by_type: dict[str, int]

