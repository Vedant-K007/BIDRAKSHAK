"""Knockout-First Risk Screen: surfaces disqualifiers before ordinary findings."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from clausedrift.schemas import ClauseDriftReport
from proofgraph.schemas import ProofGraph
from reliability.decision_engine import DecisionSummary
from risk_intelligence.contradiction_radar import ContradictionFinding
from risk_intelligence.emd_validator import EMDValidationResult
from risk_intelligence.expiry_checker import CertificateExpiryResult
from risk_intelligence.quality_and_injection import PageQualityReport
from similar_work.schemas import SimilarWorkAssessment

KnockoutCategory = Literal[
    "CONFIRMED_REQUIREMENT_FAILURE",
    "POTENTIAL_DISQUALIFICATION",
    "MISSING_EVIDENCE",
    "CONTRADICTION",
    "AMENDMENT_ISSUE",
    "HUMAN_REVIEW_REQUIRED",
]

_PRIORITY_ORDER: dict[KnockoutCategory, int] = {
    "CONFIRMED_REQUIREMENT_FAILURE": 0,
    "POTENTIAL_DISQUALIFICATION": 1,
    "MISSING_EVIDENCE": 2,
    "CONTRADICTION": 3,
    "AMENDMENT_ISSUE": 4,
    "HUMAN_REVIEW_REQUIRED": 5,
}


class KnockoutFinding(BaseModel):
    """Single prioritized risk or disqualifier finding."""

    category: KnockoutCategory
    title: str
    requirement_id: str | None = None
    source_document: str | None = None
    source_page: int | None = None
    explanation: str
    recommended_action: str


class KnockoutScreenReport(BaseModel):
    """Prioritized Knockout-First risk summary."""

    findings: list[KnockoutFinding] = Field(default_factory=list)

    def counts_by_category(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for f in self.findings:
            counts[f.category] = counts.get(f.category, 0) + 1
        return counts


class KnockoutScreen:
    """Aggregates and prioritizes potential disqualifiers across all intelligence modules."""

    def screen(
        self,
        *,
        decision_summary: DecisionSummary | None = None,
        proof_graph: ProofGraph | None = None,
        clause_drift: ClauseDriftReport | None = None,
        similar_work: SimilarWorkAssessment | None = None,
        contradictions: list[ContradictionFinding] | None = None,
        expiry_results: list[CertificateExpiryResult] | None = None,
        emd_result: EMDValidationResult | None = None,
        quality_reports: list[PageQualityReport] | None = None,
    ) -> KnockoutScreenReport:
        findings: list[KnockoutFinding] = []

        # 1. Similar-Work qualification
        if similar_work is not None:
            if similar_work.overall_status == "NOT_QUALIFIED":
                findings.append(
                    KnockoutFinding(
                        category="CONFIRMED_REQUIREMENT_FAILURE",
                        title="Similar-Work Experience Threshold Not Met",
                        requirement_id="technical.similar_work_definition",
                        explanation=similar_work.reason,
                        recommended_action="Submit qualifying completed project certificates or do not bid.",
                    )
                )
            elif similar_work.overall_status == "SEND_FOR_REVIEW":
                findings.append(
                    KnockoutFinding(
                        category="POTENTIAL_DISQUALIFICATION",
                        title="Ambiguous Similar-Work Qualification",
                        requirement_id="technical.similar_work_definition",
                        explanation=similar_work.reason,
                        recommended_action="Verify project scope alignment or raise a pre-bid query.",
                    )
                )
            elif similar_work.overall_status == "ABSTAIN":
                findings.append(
                    KnockoutFinding(
                        category="MISSING_EVIDENCE",
                        title="Missing Experience Certificate Evidence",
                        requirement_id="technical.similar_work_definition",
                        explanation=similar_work.reason,
                        recommended_action="Upload complete work completion certificates with values and dates.",
                    )
                )

        # 2. EMD Validation
        if emd_result is not None and emd_result.decision != "ACCEPT":
            cat: KnockoutCategory = (
                "MISSING_EVIDENCE" if emd_result.decision == "ABSTAIN" else "POTENTIAL_DISQUALIFICATION"
            )
            findings.append(
                KnockoutFinding(
                    category=cat,
                    title="EMD / Exemption Verification Issue",
                    requirement_id="financial.emd_amount",
                    source_document=emd_result.supporting_document,
                    source_page=emd_result.supporting_page,
                    explanation=emd_result.reason,
                    recommended_action="Provide valid EMD payment proof or tender-permitted Udyam certificate.",
                )
            )

        # 3. Certificate Expiry
        for exp in expiry_results or []:
            if exp.status == "EXPIRED":
                findings.append(
                    KnockoutFinding(
                        category="CONFIRMED_REQUIREMENT_FAILURE",
                        title=f"Expired Certificate: {exp.certificate_name}",
                        source_document=exp.evidence_document,
                        source_page=exp.evidence_page,
                        explanation=f"Expired on {exp.expiry_date} (before {exp.applicable_tender_date}).",
                        recommended_action=exp.required_action,
                    )
                )
            elif exp.status == "NEEDS_REVIEW":
                findings.append(
                    KnockoutFinding(
                        category="HUMAN_REVIEW_REQUIRED",
                        title=f"Unverified Certificate Validity: {exp.certificate_name}",
                        source_document=exp.evidence_document,
                        source_page=exp.evidence_page,
                        explanation="Validity/expiry date is missing or unclear.",
                        recommended_action=exp.required_action,
                    )
                )

        # 4. Contradiction Radar
        for c in contradictions or []:
            if c.severity == "GENUINE_CONTRADICTION":
                findings.append(
                    KnockoutFinding(
                        category="CONTRADICTION",
                        title=f"Contradictory {c.field_category}: {c.field_key}",
                        source_document=f"{c.document_a} vs {c.document_b}",
                        source_page=c.page_a,
                        explanation=c.explanation,
                        recommended_action="Reconcile conflicting bidder documents before submission.",
                    )
                )

        # 5. ClauseDrift Amendment Issues
        if clause_drift is not None:
            for item in clause_drift.items:
                if item.effective_status == "UNRESOLVED_PRECEDENCE":
                    findings.append(
                        KnockoutFinding(
                            category="AMENDMENT_ISSUE",
                            title=f"Unresolved Corrigendum Precedence: {item.requirement_name}",
                            requirement_id=item.requirement_id,
                            explanation=item.conflict_notes or "Conflicting amendments without clear precedence.",
                            recommended_action="Clarify binding clause with procuring authority via pre-bid query.",
                        )
                    )
                elif item.effective_status == "SUPERSEDED" and item.re_evaluation_result.decision == "SEND_FOR_REVIEW":
                    findings.append(
                        KnockoutFinding(
                            category="AMENDMENT_ISSUE",
                            title=f"Amended Clause Requires Re-Verification: {item.requirement_name}",
                            requirement_id=item.requirement_id,
                            explanation=item.re_evaluation_result.reason,
                            recommended_action="Re-verify bidder compliance against the updated corrigendum value.",
                        )
                    )

        # 6. Missing Evidence from ProofGraph
        if proof_graph is not None:
            for req_id in proof_graph.missing_evidence_requirements:
                node = proof_graph.get_node(req_id)
                if node is not None:
                    findings.append(
                        KnockoutFinding(
                            category="MISSING_EVIDENCE",
                            title=f"Missing Supporting Evidence: {node.requirement_name}",
                            requirement_id=req_id,
                            source_document=node.source_document,
                            source_page=node.source_page,
                            explanation=f"Required by tender ({node.source_document} p.{node.source_page}), but no supporting document uploaded.",
                            recommended_action=f"Upload: {node.satisfying_document_type}.",
                        )
                    )

        # 7. Quality & Prompt Injection Warnings
        for qr in quality_reports or []:
            if qr.injection_warnings:
                findings.append(
                    KnockoutFinding(
                        category="HUMAN_REVIEW_REQUIRED",
                        title=f"Untrusted Embedded Instruction Warning ({qr.document_name} p.{qr.page_number})",
                        source_document=qr.document_name,
                        source_page=qr.page_number,
                        explanation=f"Flagged patterns: {', '.join(qr.injection_warnings)}",
                        recommended_action="Do not follow embedded document instructions; inspect page manually.",
                    )
                )
            elif qr.quality_warnings:
                findings.append(
                    KnockoutFinding(
                        category="HUMAN_REVIEW_REQUIRED",
                        title=f"Document Quality Issue ({qr.document_name} p.{qr.page_number})",
                        source_document=qr.document_name,
                        source_page=qr.page_number,
                        explanation=f"Quality flags: {', '.join(qr.quality_warnings)}",
                        recommended_action="Re-scan or upload a clearer, uncropped page image.",
                    )
                )

        # 8. Remaining SEND_FOR_REVIEW decisions
        if decision_summary is not None:
            already_reqs = {f.requirement_id for f in findings if f.requirement_id}
            for dec in decision_summary.decisions:
                if dec.decision == "SEND_FOR_REVIEW" and dec.requirement_id not in already_reqs:
                    findings.append(
                        KnockoutFinding(
                            category="HUMAN_REVIEW_REQUIRED",
                            title=f"Human Review Required: {dec.requirement_name}",
                            requirement_id=dec.requirement_id,
                            source_document=dec.source_document,
                            source_page=dec.source_page,
                            explanation=dec.reason,
                            recommended_action="Review source page and confirm requirement manually.",
                        )
                    )

        findings.sort(key=lambda f: _PRIORITY_ORDER[f.category])
        return KnockoutScreenReport(findings=findings)

