"""Pydantic schemas for Phase 5 ClauseDrift."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from extraction.schemas import StructuredTenderExtraction
from reliability.decision_engine import RequirementDecision

ChangeCategory = Literal[
    "NEW_REQUIREMENT",
    "REMOVED_REQUIREMENT",
    "CHANGED_THRESHOLD",
    "CHANGED_DEADLINE",
    "CHANGED_EXPERIENCE",
    "CHANGED_CERTIFICATE",
    "CHANGED_CONDITION",
    "UNCHANGED",
]

EffectiveStatus = Literal[
    "EFFECTIVE",
    "SUPERSEDED",
    "REMOVED",
    "UNCHANGED",
    "UNRESOLVED_PRECEDENCE",
]


class CorrigendumAmendment(BaseModel):
    """Represents a single corrigendum/amendment document with explicit precedence metadata."""

    document_name: str
    corrigendum_number: int | None = Field(default=None, ge=1)
    issued_date_raw: str | None = None
    explicit_precedence_instruction: str | None = None
    is_deletion_notice_for: list[str] = Field(default_factory=list)
    extraction: StructuredTenderExtraction


class ClauseVersion(BaseModel):
    """Single historical version of a clause/requirement."""

    version_index: int = Field(ge=1)
    document_name: str
    page_number: int | None = Field(default=None, ge=1)
    value: Any | None = None
    clause_text: str | None = None
    is_superseded: bool = False


class ClauseDriftItem(BaseModel):
    """Side-by-side comparison and re-evaluation for a single requirement."""

    requirement_id: str
    requirement_name: str
    original_clause: str | None = None
    new_clause: str | None = None
    change_category: ChangeCategory
    previous_value: Any | None = None
    updated_value: Any | None = None
    source_page_references: list[str] = Field(default_factory=list)
    effective_status: EffectiveStatus
    dependent_requirements: list[str] = Field(default_factory=list)
    previous_decision: RequirementDecision | None = None
    re_evaluation_result: RequirementDecision
    clause_history: list[ClauseVersion] = Field(default_factory=list)
    highlight_tags: list[str] = Field(default_factory=list)
    conflict_notes: str | None = None


class ClauseDriftReport(BaseModel):
    """Complete ClauseDrift analysis across original tender and corrigenda."""

    original_documents: list[str] = Field(default_factory=list)
    corrigendum_documents: list[str] = Field(default_factory=list)
    items: list[ClauseDriftItem] = Field(default_factory=list)
    historical_decisions: list[RequirementDecision] = Field(default_factory=list)
    re_evaluated_decisions: list[RequirementDecision] = Field(default_factory=list)
    unresolved_precedence_ids: list[str] = Field(default_factory=list)
    stale_accepts_prevented: int = 0

