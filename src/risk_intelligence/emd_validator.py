"""EMD and Exemption Validator using exact tender wording."""

from __future__ import annotations

from pydantic import BaseModel

from extraction.schemas import StructuredTenderExtraction
from proofgraph.schemas import BidderEvidenceItem
from reliability.decision_engine import DecisionState


class EMDValidationResult(BaseModel):
    """Structured EMD and exemption eligibility assessment."""

    emd_required: bool | None = None
    emd_amount_raw: str | None = None
    exemption_clause_text: str | None = None
    exemption_eligible: bool | None = None
    required_exemption_proof: str | None = None
    conditions: str | None = None
    supporting_document: str | None = None
    supporting_page: int | None = None
    decision: DecisionState
    reason: str


class EMDValidator:
    """Validates EMD payment or exemption strictly against tender wording."""

    def validate(
        self,
        extraction: StructuredTenderExtraction,
        bidder_evidence: list[BidderEvidenceItem],
    ) -> EMDValidationResult:
        emd_field = extraction.financial.emd_amount
        ex_field = extraction.financial.emd_exemption_conditions

        if emd_field.extraction_status != "EXTRACTED" or emd_field.value is None:
            return EMDValidationResult(
                emd_required=None,
                decision="ABSTAIN",
                reason="EMD requirement not found on inspected tender pages.",
            )

        emd_val = str(emd_field.value)
        ex_clause = str(ex_field.value) if ex_field.extraction_status == "EXTRACTED" and ex_field.value else None

        # Check for direct EMD payment proof first
        emd_proof = next((e for e in bidder_evidence if "financial.emd_amount" in e.mapped_requirement_ids or e.category == "EMD_PROOF"), None)
        udyam_proof = next((e for e in bidder_evidence if e.category == "UDYAM_CERTIFICATE" or "udyam" in e.extracted_text.lower()), None)

        if emd_proof is not None and not emd_proof.contradicts:
            return EMDValidationResult(
                emd_required=True,
                emd_amount_raw=emd_val,
                exemption_clause_text=ex_clause,
                exemption_eligible=False,
                supporting_document=emd_proof.document_name,
                supporting_page=emd_proof.page_number,
                decision="ACCEPT",
                reason=f"EMD payment proof found in '{emd_proof.document_name}' (p.{emd_proof.page_number}).",
            )

        # Do NOT assume MSME registration automatically grants exemption!
        if udyam_proof is not None:
            if not ex_clause:
                return EMDValidationResult(
                    emd_required=True,
                    emd_amount_raw=emd_val,
                    exemption_clause_text=None,
                    exemption_eligible=None,
                    conditions="No explicit EMD exemption clause found in tender.",
                    supporting_document=udyam_proof.document_name,
                    supporting_page=udyam_proof.page_number,
                    decision="SEND_FOR_REVIEW",
                    reason=(
                        "Udyam/MSME certificate uploaded, but tender does not explicitly state an MSE EMD exemption. "
                        "MSME registration cannot be assumed to grant exemption."
                    ),
                )

            ex_lower = ex_clause.lower()
            explicitly_mentions_mse = any(k in ex_lower for k in ("mse", "msme", "udyam", "nsi", "startup"))
            if explicitly_mentions_mse and not udyam_proof.contradicts:
                return EMDValidationResult(
                    emd_required=True,
                    emd_amount_raw=emd_val,
                    exemption_clause_text=ex_clause,
                    exemption_eligible=True,
                    required_exemption_proof="Valid Udyam / MSE Registration Certificate",
                    conditions=ex_clause,
                    supporting_document=udyam_proof.document_name,
                    supporting_page=udyam_proof.page_number,
                    decision="ACCEPT",
                    reason=f"Tender explicitly permits MSE/Udyam exemption ('{ex_clause}') and valid proof was provided.",
                )

            return EMDValidationResult(
                emd_required=True,
                emd_amount_raw=emd_val,
                exemption_clause_text=ex_clause,
                exemption_eligible=None,
                conditions=ex_clause,
                supporting_document=udyam_proof.document_name,
                supporting_page=udyam_proof.page_number,
                decision="SEND_FOR_REVIEW",
                reason="Exemption conditions require manual verification against uploaded Udyam certificate.",
            )

        return EMDValidationResult(
            emd_required=True,
            emd_amount_raw=emd_val,
            exemption_clause_text=ex_clause,
            exemption_eligible=None,
            required_exemption_proof="EMD receipt/BG or tender-specified exemption certificate",
            conditions=ex_clause,
            decision="SEND_FOR_REVIEW",
            reason=f"No EMD payment proof or valid exemption certificate provided for required {emd_val}.",
        )

