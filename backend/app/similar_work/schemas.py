"""Pydantic schemas for Phase 6 Similar-Work Solver."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from reliability.decision_engine import DecisionState

CertificateQualificationStatus = Literal[
    "QUALIFIED",
    "NOT_QUALIFIED",
    "SEND_FOR_REVIEW",
    "ABSTAIN",
]


class ExperienceCriteria(BaseModel):
    """Exact experience qualification criteria extracted from the tender."""

    exact_tender_clause: str
    source_document: str
    source_page: int = Field(ge=1)
    required_project_count: int | None = Field(default=None, ge=1)
    required_project_value_raw: str | None = None
    required_project_value_inr: float | None = Field(default=None, ge=0.0)
    similarity_definition: str | None = None
    similarity_keywords: list[str] = Field(default_factory=list)
    require_completed: bool = True
    allow_ongoing: bool = False
    date_window_years: int | None = Field(default=None, ge=1)
    window_start_date: date | None = None
    window_end_date: date | None = None
    # None means unstated; never assume aggregation is allowed unless explicitly True
    aggregation_allowed: bool | None = None
    other_conditions: list[str] = Field(default_factory=list)


class ProjectCertificate(BaseModel):
    """A submitted bidder project completion certificate / work order."""

    certificate_id: str
    project_name: str
    supporting_document: str
    supporting_page: int = Field(ge=1)
    source_text: str
    extracted_value_raw: str | None = None
    extracted_value_inr: float | None = Field(default=None, ge=0.0)
    completion_date_raw: str | None = None
    completion_status: Literal["COMPLETED", "ONGOING", "INCOMPLETE", "UNKNOWN"] = "UNKNOWN"
    project_description: str | None = None
    similarity_assessment: Literal["EXPLICIT_MATCH", "NO_MATCH", "AMBIGUOUS"] | None = None


class CertificateEvaluation(BaseModel):
    """Per-certificate qualification outcome with exact tender condition & evidence."""

    certificate_id: str
    project_name: str
    extracted_value: str | None = None
    completion_date: str | None = None
    qualification_status: CertificateQualificationStatus
    exact_tender_condition: str
    supporting_document: str
    supporting_page: int = Field(ge=1)
    reason: str
    checks_passed: list[str] = Field(default_factory=list)
    checks_failed: list[str] = Field(default_factory=list)
    unresolved_issues: list[str] = Field(default_factory=list)


class SimilarWorkAssessment(BaseModel):
    """Overall experience qualification assessment across all submitted certificates."""

    overall_status: Literal["QUALIFIED", "NOT_QUALIFIED", "SEND_FOR_REVIEW", "ABSTAIN"]
    decision: DecisionState
    qualifying_project_count: int = 0
    required_project_count: int | None = None
    combined_qualifying_value_inr: float | None = None
    aggregation_allowed: bool | None = None
    aggregation_applied: bool = False
    certificate_evaluations: list[CertificateEvaluation] = Field(default_factory=list)
    reason: str
    unresolved_issues: list[str] = Field(default_factory=list)

