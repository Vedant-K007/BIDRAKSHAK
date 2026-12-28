"""Knockout-First Screening service: prioritize disqualifying conditions and readiness risks."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppHTTPException
from app.models.audit_event import AuditEvent
from app.models.clause_diff import ClauseDiff
from app.models.compliance_decision import ComplianceDecision
from app.models.contradiction import Contradiction
from app.models.document import Document
from app.models.knockout_finding import KnockoutFinding
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.schemas.knockout import KnockoutFindingResponse, KnockoutReadinessResponse


def _classify_knockout(
    req: TenderRequirement,
    dec: ComplianceDecision | None,
    ev: SupportingEvidence | None,
) -> tuple[int, str, str, str, str] | None:
    """Return (priority_rank, category, severity, reason_for_criticality, corrective_action) or None."""
    txt_low = f"{req.requirement_name} {req.source_text or ''}".lower()
    cat = req.category.upper()
    dec_val = dec.decision if dec else "ABSTAIN"

    # 1. Explicit disqualification / blacklisting clause
    if any(kw in txt_low for kw in ("disqualif", "blacklist", "reject", "liable to be rejected", "debar")) and dec_val != "ACCEPT":
        return (
            1,
            "DISQUALIFICATION_CLAUSE",
            "CRITICAL",
            "Tender clause states explicit disqualification/rejection risk if unmet.",
            dec.recommended_action if dec and dec.recommended_action else "Submit required declaration/proof immediately.",
        )

    # 2. Missing mandatory evidence
    if ev is None and dec_val in ("ABSTAIN", "SEND_FOR_REVIEW") and cat != "TENDER_INFO":
        return (
            2,
            "MISSING_MANDATORY_EVIDENCE",
            "CRITICAL",
            f"No supporting bidder evidence found for '{req.requirement_name}'.",
            f"Upload valid supporting document for '{req.requirement_name}'.",
        )

    # 3. Unmet financial eligibility
    if "FINANCIAL" in cat and dec_val != "ACCEPT":
        return (
            3,
            "UNMET_FINANCIAL_ELIGIBILITY",
            "HIGH",
            f"Financial eligibility '{req.requirement_name}' is not verified ({dec_val}).",
            "Provide audited financial statements or CA turnover certificate.",
        )

    # 4. Unmet experience eligibility
    if "EXPERIENCE" in cat and dec_val != "ACCEPT":
        return (
            4,
            "UNMET_EXPERIENCE_ELIGIBILITY",
            "HIGH",
            f"Experience eligibility '{req.requirement_name}' is not verified ({dec_val}).",
            "Upload qualifying work order and completion certificates.",
        )

    # 5. EMD or exemption issues
    if "EMD" in cat and dec_val != "ACCEPT":
        return (
            5,
            "EMD_OR_EXEMPTION_ISSUE",
            "HIGH",
            f"EMD or exemption condition '{req.requirement_name}' is unresolved.",
            "Upload EMD payment receipt or tender-compliant exemption proof.",
        )

    # 6. Expired certificate
    if ev is not None and ev.currency_status == "EXPIRED":
        return (
            6,
            "EXPIRED_CERTIFICATE",
            "HIGH",
            f"Supporting certificate expired ({ev.valid_until_raw}).",
            "Obtain and upload a renewed certificate valid through the bid deadline.",
        )

    # 9. Other mandatory review
    if dec_val == "SEND_FOR_REVIEW":
        return (
            9,
            "OTHER_MANDATORY_REVIEW",
            "MEDIUM",
            f"Requirement '{req.requirement_name}' requires human verification.",
            dec.recommended_action if dec and dec.recommended_action else "Review evidence and confirm compliance.",
        )
    return None


async def run_knockout_screening(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> KnockoutReadinessResponse:
    reqs = (
        await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
    ).scalars().all()
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    evs = {
        e.id: e
        for e in (
            await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))
        ).scalars().all()
    }
    docs = (
        await db.execute(select(Document).where(Document.analysis_id == analysis_id))
    ).scalars().all()
    diffs = (
        await db.execute(
            select(ClauseDiff).where(
                ClauseDiff.analysis_id == analysis_id,
                ClauseDiff.stale_decision_flagged.is_(True),
            )
        )
    ).scalars().all()
    contradictions = (
        await db.execute(
            select(Contradiction).where(
                Contradiction.analysis_id == analysis_id,
                Contradiction.resolution_status == "OPEN",
            )
        )
    ).scalars().all()

    dec_by_req = {d.requirement_id: d for d in decs}

    await db.execute(delete(KnockoutFinding).where(KnockoutFinding.analysis_id == analysis_id))
    await db.flush()

    findings: list[KnockoutFinding] = []
    supported_count = 0
    missing_docs_count = 0
    review_count = 0

    for req in reqs:
        dec = dec_by_req.get(req.id)
        ev = evs.get(dec.supporting_evidence_id) if dec and dec.supporting_evidence_id else None
        if dec and dec.decision == "ACCEPT":
            supported_count += 1
        if dec and dec.decision == "SEND_FOR_REVIEW":
            review_count += 1

        classified = _classify_knockout(req, dec, ev)
        if classified is None:
            continue
        rank, k_cat, sev, crit_reason, action = classified
        if k_cat == "MISSING_MANDATORY_EVIDENCE":
            missing_docs_count += 1

        kf = KnockoutFinding(
            analysis_id=analysis_id,
            requirement_id=req.id,
            decision_id=dec.id if dec else None,
            priority_rank=rank,
            category=k_cat,
            severity=sev,
            tender_clause=req.source_text or req.requirement_name,
            source_page=req.source_page,
            reason_for_criticality=crit_reason,
            available_evidence=ev.extracted_text[:300] if ev and ev.extracted_text else None,
            evidence_status=ev.validation_status if ev else "MISSING",
            compliance_decision=dec.decision if dec else "ABSTAIN",
            corrective_action=action,
            review_status="NEEDS_REVIEW" if (dec and dec.decision != "ACCEPT") else "VERIFIED",
            action_status="PENDING",
        )
        db.add(kf)
        findings.append(kf)

    # 7. Unresolved corrigendum impacts
    for df in diffs:
        kf = KnockoutFinding(
            analysis_id=analysis_id,
            requirement_id=df.affected_requirement_id,
            decision_id=df.affected_decision_id,
            priority_rank=7,
            category="UNRESOLVED_CORRIGENDUM",
            severity="HIGH",
            tender_clause=df.new_text or df.previous_text or df.change_summary,
            source_page=df.new_source_page or df.previous_source_page,
            reason_for_criticality=f"Stale decision after {df.change_classification} amendment.",
            available_evidence=None,
            evidence_status="STALE",
            compliance_decision="SEND_FOR_REVIEW",
            corrective_action="Re-evaluate affected requirement in ClauseDrift.",
            review_status="NEEDS_REVIEW",
            action_status="PENDING",
        )
        db.add(kf)
        findings.append(kf)

    # 8. Critical contradictions
    for c in contradictions:
        if c.severity in ("CRITICAL", "HIGH"):
            kf = KnockoutFinding(
                analysis_id=analysis_id,
                priority_rank=8,
                category="CRITICAL_CONTRADICTION",
                severity=c.severity,
                tender_clause=f"Cross-document conflict on {c.field_key}",
                source_page=c.page_a,
                reason_for_criticality=c.explanation,
                available_evidence=f"{c.value_a} vs {c.value_b}",
                evidence_status="CONTRADICTORY",
                compliance_decision="SEND_FOR_REVIEW",
                corrective_action="Resolve discrepancy in Contradiction Radar and re-validate.",
                review_status="NEEDS_REVIEW",
                action_status="PENDING",
            )
            db.add(kf)
            findings.append(kf)

    findings.sort(key=lambda x: x.priority_rank)

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="KNOCKOUT_SCREENING_RUN",
            details={"finding_count": len(findings)},
        )
    )
    await db.commit()
    for f in findings:
        await db.refresh(f)

    unprocessed_docs = sum(1 for d in docs if d.processing_status != "COMPLETED")
    critical_unresolved = sum(1 for f in findings if f.severity == "CRITICAL")

    return KnockoutReadinessResponse(
        analysis_id=analysis_id,
        critical_unresolved_conditions=critical_unresolved,
        potential_knockout_risks=len(findings),
        missing_mandatory_documents=missing_docs_count,
        requirements_needing_review=review_count,
        conditions_supported_by_evidence=supported_count,
        unprocessed_documents=unprocessed_docs,
        unresolved_amendment_impacts=len(diffs),
        disclaimer="Decision-support screening only; not a guarantee of tender acceptance.",
        findings=[KnockoutFindingResponse.model_validate(f) for f in findings],
    )


async def update_knockout_action(
    db: AsyncSession,
    *,
    finding_id: uuid.UUID,
    user_id: uuid.UUID,
    action_status: str,
) -> KnockoutFindingResponse:
    kf = (await db.execute(select(KnockoutFinding).where(KnockoutFinding.id == finding_id))).scalar_one_or_none()
    if kf is None:
        raise AppHTTPException(status_code=404, detail="Knockout finding not found.", error_code="KNOCKOUT_NOT_FOUND")
    kf.action_status = action_status
    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=kf.analysis_id,
            event_type="KNOCKOUT_ACTION_UPDATED",
            details={"finding_id": str(kf.id), "action_status": action_status},
        )
    )
    await db.commit()
    await db.refresh(kf)
    return KnockoutFindingResponse.model_validate(kf)

