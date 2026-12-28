"""ProofGraph service connecting tender requirements, bidder evidence, and decisions."""

from __future__ import annotations

import uuid
from datetime import date

from extraction.schemas import StructuredTenderExtraction
from proofgraph.classifier import assess_evidence_currency, classify_supporting_document
from proofgraph.schemas import (
    BidderEvidenceItem,
    CurrencyStatus,
    ProofGraph,
    ProofGraphAuditEvent,
    ProofNode,
    SufficiencyStatus,
    SupportingDocCategory,
)
from reliability.decision_engine import DecisionSummary, RequirementDecision

_EXPECTED_DOC_FOR_REQ: dict[str, tuple[SupportingDocCategory, str]] = {
    "financial.emd_amount": ("EMD_PROOF", "EMD payment receipt / Bank Guarantee or Udyam MSME exemption certificate"),
    "financial.emd_exemption_conditions": ("UDYAM_CERTIFICATE", "Valid Udyam / MSE Registration Certificate"),
    "financial.minimum_annual_turnover": ("TURNOVER_CERTIFICATE", "CA-certified Annual Turnover Certificate with UDIN"),
    "financial.net_worth_requirements": ("FINANCIAL_STATEMENT", "CA-certified Net Worth / Audited Balance Sheet"),
    "technical.similar_work_definition": ("WORK_COMPLETION_CERTIFICATE", "Work Completion Certificates & Work Orders"),
    "technical.minimum_project_count": ("WORK_COMPLETION_CERTIFICATE", "Work Completion Certificates for qualifying projects"),
    "technical.minimum_project_value": ("WORK_COMPLETION_CERTIFICATE", "Work Completion Certificates showing order values"),
}


class ProofGraphService:
    """Builds a traceable ProofGraph from extraction, decisions, and bidder evidence."""

    def build(
        self,
        extraction: StructuredTenderExtraction,
        decision_summary: DecisionSummary,
        bidder_evidence: list[BidderEvidenceItem],
        *,
        uploaded_documents: list[str] | None = None,
        reference_date: date | None = None,
    ) -> ProofGraph:
        audit: list[ProofGraphAuditEvent] = []
        uploaded_docs = sorted(
            set(uploaded_documents or []) | {ev.document_name for ev in bidder_evidence}
        )

        # Classify each evidence item and index by mapped_requirement_ids
        classified_evidence: list[BidderEvidenceItem] = []
        ev_by_req: dict[str, list[BidderEvidenceItem]] = {}
        linked_ids: set[str] = set()

        for item in bidder_evidence:
            cat = item.category or classify_supporting_document(item.document_name, item.extracted_text)
            enriched = item.model_copy(update={"category": cat})
            classified_evidence.append(enriched)
            for req_id in enriched.mapped_requirement_ids:
                ev_by_req.setdefault(req_id, []).append(enriched)
                linked_ids.add(enriched.evidence_id)

        nodes: list[ProofNode] = []
        missing_reqs: list[str] = []
        contradictory_reqs: list[str] = []

        for dec in decision_summary.decisions:
            node = self._build_node(
                dec=dec,
                matched_evidence=ev_by_req.get(dec.requirement_id, []),
                uploaded_docs=uploaded_docs,
                reference_date=reference_date,
            )
            nodes.append(node)
            if node.requirement_exists and not node.evidence_found:
                missing_reqs.append(node.requirement_id)
            if node.contradictions:
                contradictory_reqs.append(node.requirement_id)
            audit.append(
                ProofGraphAuditEvent(
                    event_type="NODE_BUILT",
                    requirement_id=node.requirement_id,
                    message=(
                        f"decision={node.final_decision}, req_exists={node.requirement_exists}, "
                        f"ev_found={node.evidence_found}, relevant={node.evidence_relevant}, "
                        f"sufficient={node.evidence_sufficient}, verified={node.evidence_verified}"
                    ),
                )
            )

        unlinked = [ev for ev in classified_evidence if ev.evidence_id not in linked_ids]
        for ev in unlinked:
            audit.append(
                ProofGraphAuditEvent(
                    event_type="UNLINKED_EVIDENCE",
                    message=f"Evidence '{ev.evidence_id}' ({ev.document_name} p.{ev.page_number}) has no mapped requirement.",
                )
            )

        return ProofGraph(
            graph_id=str(uuid.uuid4()),
            tender_documents=list(extraction.documents_processed),
            uploaded_bidder_documents=uploaded_docs,
            nodes=nodes,
            missing_evidence_requirements=missing_reqs,
            contradictory_requirements=contradictory_reqs,
            unlinked_evidence=unlinked,
            audit_history=audit,
        )

    def _build_node(
        self,
        *,
        dec: RequirementDecision,
        matched_evidence: list[BidderEvidenceItem],
        uploaded_docs: list[str],
        reference_date: date | None,
    ) -> ProofNode:
        req_exists = dec.source_document is not None and dec.source_page is not None and bool((dec.source_text or "").strip())
        expected_cat, satisfying_desc = _EXPECTED_DOC_FOR_REQ.get(
            dec.requirement_id, ("OTHER", "Relevant tender-specified supporting document")
        )

        primary_ev = matched_evidence[0] if matched_evidence else None
        ev_found = primary_ev is not None
        if not ev_found and dec.supporting_document and dec.supporting_page and (dec.supporting_text or "").strip():
            ev_found = True

        sup_doc = primary_ev.document_name if primary_ev else (dec.supporting_document if ev_found else None)
        sup_page = primary_ev.page_number if primary_ev else (dec.supporting_page if ev_found else None)
        sup_text = primary_ev.extracted_text if primary_ev else (dec.supporting_text if ev_found else None)
        sup_cat = primary_ev.category if primary_ev else None

        # Relevance: category matches expected category or expected is OTHER
        ev_relevant = bool(
            ev_found
            and (
                expected_cat == "OTHER"
                or sup_cat == expected_cat
                or (dec.requirement_id == "financial.emd_amount" and sup_cat in ("EMD_PROOF", "UDYAM_CERTIFICATE"))
            )
        )

        # Currency assessment
        currency_status: CurrencyStatus = "NOT_APPLICABLE"
        if ev_found:
            if primary_ev and primary_ev.valid_until_raw:
                currency_status = assess_evidence_currency(
                    primary_ev.valid_until_raw, reference_date=reference_date
                )
            else:
                currency_status = "UNKNOWN"

        # Contradictions
        contradictions: list[str] = []
        for ev in matched_evidence:
            if ev.contradicts:
                contradictions.append(ev.contradiction_reason or f"Contradiction in {ev.document_name} p.{ev.page_number}")
        if currency_status == "EXPIRED":
            contradictions.append(f"Supporting document '{sup_doc}' is expired ({primary_ev.valid_until_raw if primary_ev else ''}).")

        # Sufficiency (never conflated with mere existence)
        if not req_exists:
            sufficiency_status: SufficiencyStatus = "NOT_APPLICABLE"
            ev_sufficient = False
        elif not ev_found or not ev_relevant:
            sufficiency_status = "INSUFFICIENT"
            ev_sufficient = False
        elif contradictions or dec.unresolved_issues:
            sufficiency_status = "INSUFFICIENT"
            ev_sufficient = False
        elif dec.decision == "ACCEPT":
            sufficiency_status = "SUFFICIENT"
            ev_sufficient = True
        else:
            sufficiency_status = "UNKNOWN"
            ev_sufficient = False

        ev_verified = bool(
            req_exists
            and ev_found
            and ev_relevant
            and ev_sufficient
            and dec.decision == "ACCEPT"
            and not contradictions
        )

        unresolved = list(dec.unresolved_issues)
        if req_exists and not ev_found and dec.requirement_id in _EXPECTED_DOC_FOR_REQ:
            msg = f"Missing supporting document: {satisfying_desc}."
            if msg not in unresolved:
                unresolved.append(msg)
        if ev_found and not ev_relevant:
            unresolved.append(
                f"Uploaded evidence '{sup_doc}' (classified as {sup_cat}) may not satisfy '{expected_cat}'."
            )
        if currency_status == "EXPIRED":
            unresolved.append(f"Evidence '{sup_doc}' has expired.")

        return ProofNode(
            requirement_id=dec.requirement_id,
            requirement_name=dec.requirement_name,
            original_tender_clause=dec.source_text,
            source_document=dec.source_document,
            source_page=dec.source_page,
            source_text=dec.source_text,
            supporting_document=sup_doc,
            supporting_page=sup_page,
            supporting_text=sup_text,
            supporting_category=sup_cat,
            requirement_exists=req_exists,
            evidence_found=ev_found,
            evidence_relevant=ev_relevant,
            evidence_sufficient=ev_sufficient,
            evidence_verified=ev_verified,
            sufficiency_status=sufficiency_status,
            currency_status=currency_status,
            contradictions=contradictions,
            validation_checks=list(dec.validation_checks),
            final_decision=dec.decision,
            what_tender_demands=dec.source_text or "Requirement not found on inspected tender pages.",
            satisfying_document_type=satisfying_desc,
            uploaded_documents=uploaded_docs,
            evidence_found_summary=(
                f"{sup_doc} (p.{sup_page}): {sup_text}" if ev_found else "No supporting evidence found."
            ),
            is_sufficient=ev_sufficient,
            unresolved_items=unresolved,
            decision_explanation=dec.reason,
        )

