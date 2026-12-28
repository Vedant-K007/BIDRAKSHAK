"""Pydantic schemas for Phase 2 Tender Intelligence Engine."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ExtractionStatus = Literal["EXTRACTED", "MISSING", "AMBIGUOUS", "FAILED"]
EvidenceType = Literal["EXPLICIT", "INFERRED"]


class NormalizedCurrency(BaseModel):
    """Preserves original monetary text alongside optional normalized INR amount."""

    raw_text: str
    amount_inr: float | None = Field(default=None, ge=0.0)
    unit_detected: str | None = None


class NormalizedDate(BaseModel):
    """Preserves original date text alongside optional normalized ISO date/datetime."""

    raw_text: str
    iso_date: str | None = None
    iso_datetime: str | None = None


class ExtractedField(BaseModel):
    """Traceable tender requirement field with mandatory page-level evidence."""

    value: Any | None = None
    source_document: str | None = None
    page_number: int | None = Field(default=None, ge=1)
    source_text: str | None = None
    extraction_status: ExtractionStatus = "MISSING"
    evidence_type: EvidenceType = "EXPLICIT"
    normalized_currency: NormalizedCurrency | None = None
    normalized_date: NormalizedDate | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _enforce_evidence_and_missing_rules(self) -> "ExtractedField":
        if self.extraction_status == "MISSING" and self.value is not None:
            raise ValueError("MISSING fields must have value=None.")
        if self.extraction_status == "EXTRACTED":
            if self.value is None:
                raise ValueError("EXTRACTED fields must have a non-null value.")
            if not self.source_document or self.page_number is None or not (self.source_text or "").strip():
                raise ValueError(
                    "Every EXTRACTED non-null value must include source_document, page_number, and source_text."
                )
        return self

    @classmethod
    def missing(cls, *, notes: str | None = None) -> "ExtractedField":
        """Construct an explicit MISSING field."""
        return cls(value=None, extraction_status="MISSING", notes=notes)


class TenderIdentity(BaseModel):
    """Category 1: Tender identity fields."""

    tender_title: ExtractedField = Field(default_factory=ExtractedField.missing)
    tender_reference_number: ExtractedField = Field(default_factory=ExtractedField.missing)
    department: ExtractedField = Field(default_factory=ExtractedField.missing)
    issuing_authority: ExtractedField = Field(default_factory=ExtractedField.missing)
    estimated_contract_value: ExtractedField = Field(default_factory=ExtractedField.missing)


class TenderTimeline(BaseModel):
    """Category 2: Tender timeline fields."""

    publication_date: ExtractedField = Field(default_factory=ExtractedField.missing)
    pre_bid_meeting_date: ExtractedField = Field(default_factory=ExtractedField.missing)
    clarification_deadline: ExtractedField = Field(default_factory=ExtractedField.missing)
    submission_deadline: ExtractedField = Field(default_factory=ExtractedField.missing)
    opening_date: ExtractedField = Field(default_factory=ExtractedField.missing)


class FinancialRequirements(BaseModel):
    """Category 3: Financial requirements."""

    emd_amount: ExtractedField = Field(default_factory=ExtractedField.missing)
    emd_exemption_conditions: ExtractedField = Field(default_factory=ExtractedField.missing)
    minimum_annual_turnover: ExtractedField = Field(default_factory=ExtractedField.missing)
    net_worth_requirements: ExtractedField = Field(default_factory=ExtractedField.missing)
    financial_year_period: ExtractedField = Field(default_factory=ExtractedField.missing)


class TechnicalEligibility(BaseModel):
    """Category 4: Technical eligibility requirements."""

    similar_work_definition: ExtractedField = Field(default_factory=ExtractedField.missing)
    minimum_project_count: ExtractedField = Field(default_factory=ExtractedField.missing)
    minimum_project_value: ExtractedField = Field(default_factory=ExtractedField.missing)
    required_completion_period: ExtractedField = Field(default_factory=ExtractedField.missing)
    experience_date_window: ExtractedField = Field(default_factory=ExtractedField.missing)


class MandatoryDocuments(BaseModel):
    """Category 5: Mandatory supporting documents."""

    certificates: list[ExtractedField] = Field(default_factory=list)
    registrations: list[ExtractedField] = Field(default_factory=list)
    declarations: list[ExtractedField] = Field(default_factory=list)
    financial_statements: list[ExtractedField] = Field(default_factory=list)
    technical_documents: list[ExtractedField] = Field(default_factory=list)
    other_required_attachments: list[ExtractedField] = Field(default_factory=list)


class AdditionalConditions(BaseModel):
    """Category 6: Additional tender conditions."""

    disqualification_clauses: list[ExtractedField] = Field(default_factory=list)
    special_eligibility_restrictions: list[ExtractedField] = Field(default_factory=list)
    required_formats: list[ExtractedField] = Field(default_factory=list)
    other_mandatory_conditions: list[ExtractedField] = Field(default_factory=list)


class PageProcessingStatus(BaseModel):
    """Tracks per-page processing outcome including failures."""

    document_name: str
    page_number: int = Field(ge=1)
    image_path: str | None = None
    status: Literal["success", "failed"]
    raw_output_artifact_path: str | None = None
    error_type: str | None = None
    error_message: str | None = None


class StructuredTenderExtraction(BaseModel):
    """Complete Phase 2 structured tender extraction output."""

    model_config = ConfigDict(protected_namespaces=())

    is_synthetic_fixture: bool = False
    model_id: str
    documents_processed: list[str] = Field(default_factory=list)
    page_statuses: list[PageProcessingStatus] = Field(default_factory=list)
    identity: TenderIdentity = Field(default_factory=TenderIdentity)
    timeline: TenderTimeline = Field(default_factory=TenderTimeline)
    financial: FinancialRequirements = Field(default_factory=FinancialRequirements)
    technical: TechnicalEligibility = Field(default_factory=TechnicalEligibility)
    mandatory_documents: MandatoryDocuments = Field(default_factory=MandatoryDocuments)
    additional_conditions: AdditionalConditions = Field(default_factory=AdditionalConditions)

