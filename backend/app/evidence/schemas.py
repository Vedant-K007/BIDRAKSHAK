"""Pydantic schemas for Phase 4 ProofGraph."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from reliability.decision_engine import DecisionState

SupportingDocCategory = Literal[
    "UDYAM_CERTIFICATE",
    "TURNOVER_CERTIFICATE",
    "WORK_COMPLETION_CERTIFICATE",
    "SELF_DECLARATION",
    "REGISTRATION_CERTIFICATE",
    "FINANCIAL_STATEMENT",
    "TECHNICAL_DOCUMENT",
    "EMD_PROOF",
    "OTHER",
]

SufficiencyStatus = Literal["SUFFICIENT", "INSUFFICIENT", "UNKNOWN", "NOT_APPLICABLE"]
CurrencyStatus = Literal["CURRENT", "EXPIRED", "EXPIRING_SOON", "UNKNOWN", "NOT_APPLICABLE"]


class BidderEvidenceItem(BaseModel):
    """A single piece of bidder-uploaded supporting evidence with page reference."""

    evidence_id: str
    document_name: str
    page_number: int = Field(ge=1)
    extracted_text: str
    category: SupportingDocCategory | None = None
    mapped_requirement_ids: list[str] = Field(default_factory=list)
    valid_until_raw: str | None = None
    contradicts: bool = False
    contradiction_reason: str | None = None

    @model_validator(mode="after")
    def _require_non_empty_text(self) -> "BidderEvidenceItem":
        if not self.document_name.strip() or not self.extracted_text.strip():
            raise ValueError("BidderEvidenceItem must have non-empty document_name and extracted_text.")
        return self


class ProofNode(BaseModel):
    """Complete traceable link from a tender requirement to bidder evidence and decision."""

    requirement_id: str
    requirement_name: str

    # Original tender clause & source
    original_tender_clause: str | None = None
    source_document: str | None = None
    source_page: int | None = Field(default=None, ge=1)
    source_text: str | None = None

    # Bidder supporting evidence
    supporting_document: str | None = None
    supporting_page: int | None = Field(default=None, ge=1)
    supporting_text: str | None = None
    supporting_category: SupportingDocCategory | None = None

    # Distinct 5-stage verification flags (never conflated)
    requirement_exists: bool
    evidence_found: bool
    evidence_relevant: bool
    evidence_sufficient: bool
    evidence_verified: bool

    # Assessments
    sufficiency_status: SufficiencyStatus
    currency_status: CurrencyStatus
    contradictions: list[str] = Field(default_factory=list)
    validation_checks: list[str] = Field(default_factory=list)
    final_decision: DecisionState

    # Reviewer-facing summary fields
    what_tender_demands: str
    satisfying_document_type: str
    uploaded_documents: list[str] = Field(default_factory=list)
    evidence_found_summary: str
    is_sufficient: bool
    unresolved_items: list[str] = Field(default_factory=list)
    decision_explanation: str

    @model_validator(mode="after")
    def _enforce_no_fabricated_references(self) -> "ProofNode":
        if self.evidence_found:
            if not self.supporting_document or self.supporting_page is None or not (self.supporting_text or "").strip():
                raise ValueError(
                    "ProofNode with evidence_found=True must have supporting_document, "
                    "supporting_page, and supporting_text."
                )
        if self.evidence_verified and not (self.requirement_exists and self.evidence_found and self.evidence_relevant and self.evidence_sufficient):
            raise ValueError(
                "evidence_verified=True requires requirement_exists, evidence_found, "
                "evidence_relevant, and evidence_sufficient to all be True."
            )
        return self


class ProofGraphAuditEvent(BaseModel):
    """Audit event recorded during ProofGraph construction."""

    timestamp_utc: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    event_type: str
    requirement_id: str | None = None
    message: str


class ProofGraph(BaseModel):
    """Complete ProofGraph linking requirements, evidence, unlinked uploads, and audit log."""

    graph_id: str
    created_at_utc: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    tender_documents: list[str] = Field(default_factory=list)
    uploaded_bidder_documents: list[str] = Field(default_factory=list)
    nodes: list[ProofNode] = Field(default_factory=list)
    missing_evidence_requirements: list[str] = Field(default_factory=list)
    contradictory_requirements: list[str] = Field(default_factory=list)
    unlinked_evidence: list[BidderEvidenceItem] = Field(default_factory=list)
    audit_history: list[ProofGraphAuditEvent] = Field(default_factory=list)

    def get_node(self, requirement_id: str) -> ProofNode | None:
        return next((n for n in self.nodes if n.requirement_id == requirement_id), None)

