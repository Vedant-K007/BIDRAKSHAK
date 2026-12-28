"""Independent Zero Silent Errors Reliability Validation Engine."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_event import AuditEvent
from app.models.compliance_decision import ComplianceDecision
from app.models.corrigendum import Corrigendum
from app.models.document import Document
from app.models.document_page import DocumentPage
from app.models.inference_output import RawInferenceOutput
from app.models.reliability_finding import ReliabilityFinding
from app.models.reliability_validation import ReliabilityValidationRecord
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.schemas.reliability import ReliabilityDashboardResponse

RULE_VERSION = "1.0.0"

_SEVERITY_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _downgrade(current: str, target: str) -> str:
    """Only allow downgrading safety level: ACCEPT -> SEND_FOR_REVIEW -> ABSTAIN."""
    order = {"ACCEPT": 0, "SEND_FOR_REVIEW": 1, "ABSTAIN": 2}
    return target if order[target] > order[current] else current


async def run_reliability_validation(
    db: AsyncSession,
    *,
    analysis_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ReliabilityDashboardResponse:
    """Independently validate every current ComplianceDecision for an analysis."""
    reqs = {
        r.id: r
        for r in (
            await db.execute(select(TenderRequirement).where(TenderRequirement.analysis_id == analysis_id))
        ).scalars().all()
    }
    decs = (
        await db.execute(
            select(ComplianceDecision).where(
                ComplianceDecision.analysis_id == analysis_id,
                ComplianceDecision.is_current.is_(True),
            )
        )
    ).scalars().all()
    docs = {
        d.id: d
        for d in (await db.execute(select(Document).where(Document.analysis_id == analysis_id))).scalars().all()
    }
    evs = {
        e.id: e
        for e in (
            await db.execute(select(SupportingEvidence).where(SupportingEvidence.analysis_id == analysis_id))
        ).scalars().all()
    }
    pages = (
        await db.execute(
            select(DocumentPage)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis_id)
        )
    ).scalars().all()
    raws = (
        await db.execute(
            select(RawInferenceOutput)
            .join(DocumentPage, RawInferenceOutput.document_page_id == DocumentPage.id)
            .join(Document, DocumentPage.document_id == Document.id)
            .where(Document.analysis_id == analysis_id)
        )
    ).scalars().all()
    corrigenda = (
        await db.execute(select(Corrigendum).where(Corrigendum.analysis_id == analysis_id))
    ).scalars().all()

    unreadable_pages = [p for p in pages if not p.is_readable]
    failed_raws = [rw for rw in raws if rw.status != "success"]

    # Check cross-document business_name / gstin contradictions across SupportingEvidence
    biz_names = {
        " ".join(str((e.extracted_fields or {}).get("business_name") or "").lower().split())
        for e in evs.values()
        if (e.extracted_fields or {}).get("business_name")
    }
    gstins = {
        str((e.extracted_fields or {}).get("gstin") or "").strip().upper()
        for e in evs.values()
        if (e.extracted_fields or {}).get("gstin")
    }
    cross_doc_contradiction = len(biz_names) > 1 or len(gstins) > 1

    # Clear prior OPEN findings & validation records for fresh re-validation (preserve RESOLVED findings)
    await db.execute(
        delete(ReliabilityFinding).where(
            ReliabilityFinding.analysis_id == analysis_id,
            ReliabilityFinding.resolution_status == "OPEN",
        )
    )
    await db.execute(
        delete(ReliabilityValidationRecord).where(ReliabilityValidationRecord.analysis_id == analysis_id)
    )
    await db.flush()

    findings_created: list[ReliabilityFinding] = []

    # I. Partial processing / unreadable pages check at analysis level
    if unreadable_pages:
        affected_docs = list({docs[p.document_id].original_filename for p in unreadable_pages if p.document_id in docs})
        f = ReliabilityFinding(
            analysis_id=analysis_id,
            reason_code="UNREADABLE_DOCUMENT",
            severity="HIGH",
            explanation=f"{len(unreadable_pages)} page(s) failed readability/quality checks and could not be reliably read.",
            affected_documents=affected_docs,
            page_references=[f"p.{p.page_number}" for p in unreadable_pages],
            recommended_action="Re-scan and upload clearer document pages.",
        )
        db.add(f)
        findings_created.append(f)

    if failed_raws:
        f = ReliabilityFinding(
            analysis_id=analysis_id,
            reason_code="MODEL_INFERENCE_FAILURE",
            severity="HIGH",
            explanation=f"{len(failed_raws)} page inference(s) failed or produced malformed output.",
            affected_documents=[],
            page_references=[],
            recommended_action="Retry failed page inference or verify Patram 1.5 availability.",
        )
        db.add(f)
        findings_created.append(f)

    latest_corr_at = max((c.created_at for c in corrigenda), default=None)

    for dec in decs:
        req = reqs.get(dec.requirement_id)
        if req is None:
            continue

        proposed = dec.decision
        validated = proposed
        checks: list[str] = []
        failed_checks: list[str] = []
        reason_codes: list[str] = []
        downgrade_reasons: list[str] = []

        def _add_finding(
            code: str,
            sev: str,
            expl: str,
            action: str,
            aff_docs: list[str] | None = None,
            pg_refs: list[str] | None = None,
        ) -> None:
            reason_codes.append(code)
            failed_checks.append(code)
            rf = ReliabilityFinding(
                analysis_id=analysis_id,
                requirement_id=req.id,
                decision_id=dec.id,
                reason_code=code,
                severity=sev,
                explanation=expl,
                affected_documents=aff_docs or [],
                page_references=pg_refs or [],
                recommended_action=action,
            )
            db.add(rf)
            findings_created.append(rf)

        # B & C: Tender source document and page reference verification
        src_doc = docs.get(req.source_document_id) if req.source_document_id else None
        if req.extraction_status == "EXTRACTED":
            if src_doc is None or req.source_page is None or not (req.source_text or "").strip():
                checks.append("tender_source_ref:FAILED")
                _add_finding(
                    "INVALID_SOURCE_REFERENCE",
                    "HIGH",
                    f"Requirement '{req.requirement_name}' lacks a verified tender document, page number, or verbatim source text.",
                    "Verify the requirement manually against the original tender PDF.",
                )
                if validated == "ACCEPT":
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Missing verified tender source reference")
            elif src_doc.page_count is not None and (req.source_page < 1 or req.source_page > src_doc.page_count):
                checks.append("tender_page_bounds:FAILED")
                _add_finding(
                    "PAGE_REFERENCE_MISMATCH",
                    "HIGH",
                    f"Source page {req.source_page} is out of bounds for '{src_doc.original_filename}' ({src_doc.page_count} pages).",
                    "Re-run extraction and inspect actual document page count.",
                    [src_doc.original_filename],
                    [f"p.{req.source_page}"],
                )
                if validated == "ACCEPT":
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Tender source page out of bounds")
            else:
                checks.append("tender_source_ref:PASSED")

        # J: Unsupported inference check
        if req.evidence_type == "INFERRED" and proposed == "ACCEPT":
            checks.append("explicitness:INFERRED")
            _add_finding(
                "UNSUPPORTED_INFERENCE",
                "MEDIUM",
                f"Requirement '{req.requirement_name}' was inferred rather than explicitly stated.",
                "Confirm requirement explicitly in tender document.",
                [src_doc.original_filename] if src_doc else [],
                [f"p.{req.source_page}"] if req.source_page else [],
            )
            validated = _downgrade(validated, "SEND_FOR_REVIEW")
            downgrade_reasons.append("Inferred requirement cannot be ACCEPT")

        # A & D: Supporting evidence verification for non-metadata requirements
        ev = evs.get(dec.supporting_evidence_id) if dec.supporting_evidence_id else None
        ev_doc = docs.get(ev.document_id) if ev else None
        if req.category != "TENDER_INFO":
            if ev is None:
                if proposed == "ACCEPT":
                    checks.append("supporting_evidence:MISSING")
                    _add_finding(
                        "UNSUPPORTED_ACCEPTANCE",
                        "CRITICAL",
                        f"Proposed ACCEPT for '{req.requirement_name}' has no supporting bidder evidence.",
                        f"Upload supporting proof for '{req.requirement_name}'.",
                    )
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Unsupported ACCEPT without supporting evidence")
                elif dec.verification_result == "MISSING_EVIDENCE":
                    _add_finding(
                        "MISSING_EVIDENCE",
                        "HIGH",
                        f"No supporting bidder document found for '{req.requirement_name}'.",
                        dec.recommended_action or "Upload required supporting document.",
                    )
            else:
                # Verify supporting doc belongs to this analysis and page is valid
                if ev.analysis_id != analysis_id or ev_doc is None or ev_doc.analysis_id != analysis_id:
                    _add_finding(
                        "INVALID_SOURCE_REFERENCE",
                        "HIGH",
                        "Supporting evidence references a document outside this analysis.",
                        "Re-run compliance matching.",
                    )
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Cross-analysis evidence reference")
                elif ev_doc.page_count is not None and (ev.page_number < 1 or ev.page_number > ev_doc.page_count):
                    _add_finding(
                        "PAGE_REFERENCE_MISMATCH",
                        "HIGH",
                        f"Supporting page {ev.page_number} out of bounds for '{ev_doc.original_filename}'.",
                        "Re-verify supporting document page.",
                        [ev_doc.original_filename],
                        [f"p.{ev.page_number}"],
                    )
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Supporting page out of bounds")
                elif not ev.extracted_text.strip() and proposed == "ACCEPT":
                    _add_finding(
                        "UNSUPPORTED_ACCEPTANCE",
                        "CRITICAL",
                        f"Proposed ACCEPT for '{req.requirement_name}' has empty extracted supporting text.",
                        "Verify supporting document content manually.",
                        [ev_doc.original_filename],
                        [f"p.{ev.page_number}"],
                    )
                    validated = _downgrade(validated, "ABSTAIN")
                    downgrade_reasons.append("Empty supporting text")
                else:
                    checks.append("supporting_evidence_ref:PASSED")

                # G: Expired certificate
                if ev.currency_status == "EXPIRED":
                    _add_finding(
                        "EXPIRED_CERTIFICATE",
                        "HIGH",
                        f"Supporting document '{ev_doc.original_filename if ev_doc else ''}' is expired ({ev.valid_until_raw}).",
                        "Upload renewed, valid certificate.",
                        [ev_doc.original_filename] if ev_doc else [],
                        [f"p.{ev.page_number}"],
                    )
                    if validated == "ACCEPT":
                        validated = _downgrade(validated, "SEND_FOR_REVIEW")
                        downgrade_reasons.append("Expired supporting certificate")

                # F: Contradictory evidence
                if ev.contradicts or cross_doc_contradiction:
                    _add_finding(
                        "CONTRADICTORY_EVIDENCE",
                        "HIGH",
                        "Contradictory company or document details detected across bidder evidence.",
                        "Reconcile conflicting details across uploaded documents.",
                        [ev_doc.original_filename] if ev_doc else [],
                        [f"p.{ev.page_number}"],
                    )
                    if validated == "ACCEPT":
                        validated = _downgrade(validated, "SEND_FOR_REVIEW")
                        downgrade_reasons.append("Contradictory evidence detected")

        # H: Stale decision check (corrigendum uploaded or requirement updated after decision)
        dec_ts = _as_utc(dec.created_at)
        corr_ts = _as_utc(latest_corr_at)
        req_ts = _as_utc(req.updated_at)
        is_stale = bool(
            (corr_ts and dec_ts and corr_ts > dec_ts)
            or (req_ts and dec_ts and req_ts > dec_ts)
        )
        if is_stale:
            _add_finding(
                "STALE_COMPLIANCE_DECISION",
                "HIGH",
                f"Decision for '{req.requirement_name}' predates a newer corrigendum or requirement update.",
                "Re-run compliance analysis against the updated tender clause.",
            )
            if validated == "ACCEPT":
                validated = _downgrade(validated, "SEND_FOR_REVIEW")
                downgrade_reasons.append("Stale decision after corrigendum/requirement update")

        # I: If unreadable tender pages exist, do not allow unchecked ACCEPT on missing/affected items
        if unreadable_pages and validated == "ACCEPT" and req.category != "TENDER_INFO":
            _add_finding(
                "INCOMPLETE_DOCUMENT_PROCESSING",
                "MEDIUM",
                "Some document pages were unreadable; decision requires human confirmation.",
                "Review unreadable pages before finalizing bid.",
            )
            validated = _downgrade(validated, "SEND_FOR_REVIEW")
            downgrade_reasons.append("Incomplete document processing")

        was_downgraded = validated != proposed
        downgrade_reason = "; ".join(downgrade_reasons) if was_downgraded else None

        target_decision_id = dec.id
        if was_downgraded:
            dec.is_current = False
            new_dec = ComplianceDecision(
                analysis_id=dec.analysis_id,
                requirement_id=dec.requirement_id,
                supporting_evidence_id=dec.supporting_evidence_id,
                previous_decision_id=dec.id,
                decision=validated,
                verification_result="RELIABILITY_DOWNGRADED",
                reason=f"{dec.reason} [Reliability Downgrade: {downgrade_reason}]",
                recommended_action=dec.recommended_action or "Resolve reliability findings before submission.",
                validation_checks=list(dec.validation_checks) + checks + [f"reliability_downgrade:{validated}"],
                unresolved_issues=list(dec.unresolved_issues) + downgrade_reasons,
                is_synthetic_fixture=dec.is_synthetic_fixture,
                is_current=True,
            )
            db.add(new_dec)
            await db.flush()
            await db.refresh(new_dec)
            target_decision_id = new_dec.id

        db.add(
            ReliabilityValidationRecord(
                analysis_id=analysis_id,
                decision_id=target_decision_id,
                requirement_id=req.id,
                proposed_decision=proposed,
                validated_decision=validated,
                was_downgraded=was_downgraded,
                downgrade_reason=downgrade_reason,
                validation_checks=checks,
                failed_checks=failed_checks,
                reason_codes=reason_codes,
                rule_version=RULE_VERSION,
            )
        )

    db.add(
        AuditEvent(
            user_id=user_id,
            analysis_id=analysis_id,
            event_type="RELIABILITY_VALIDATION_COMPLETED",
            details={
                "decisions_validated": len(decs),
                "findings_created": len(findings_created),
                "rule_version": RULE_VERSION,
            },
        )
    )
    await db.commit()
    return await get_reliability_dashboard(db, analysis_id=analysis_id)


async def get_reliability_dashboard(
    db: AsyncSession, *, analysis_id: uuid.UUID
) -> ReliabilityDashboardResponse:
    vals = (
        await db.execute(
            select(ReliabilityValidationRecord).where(ReliabilityValidationRecord.analysis_id == analysis_id)
        )
    ).scalars().all()
    findings = (
        await db.execute(
            select(ReliabilityFinding).where(ReliabilityFinding.analysis_id == analysis_id)
        )
    ).scalars().all()
    open_findings = [f for f in findings if f.resolution_status == "OPEN"]

    return ReliabilityDashboardResponse(
        analysis_id=analysis_id,
        total_decisions_validated=len(vals),
        accept_count=sum(1 for v in vals if v.validated_decision == "ACCEPT"),
        send_for_review_count=sum(1 for v in vals if v.validated_decision == "SEND_FOR_REVIEW"),
        abstain_count=sum(1 for v in vals if v.validated_decision == "ABSTAIN"),
        unsupported_accept_blocked=sum(
            1 for v in vals if v.was_downgraded and v.proposed_decision == "ACCEPT"
        ),
        invalid_source_references=sum(
            1 for f in findings if f.reason_code in ("INVALID_SOURCE_REFERENCE", "PAGE_REFERENCE_MISMATCH")
        ),
        contradictions_detected=sum(1 for f in findings if f.reason_code == "CONTRADICTORY_EVIDENCE"),
        stale_decisions_identified=sum(1 for f in findings if f.reason_code == "STALE_COMPLIANCE_DECISION"),
        unresolved_critical_findings=sum(1 for f in open_findings if f.severity == "CRITICAL"),
        total_open_findings=len(open_findings),
    )

