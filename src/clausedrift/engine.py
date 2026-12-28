"""ClauseDrift engine: compares original tender clauses with corrigenda and re-evaluates decisions."""

from __future__ import annotations

from typing import Any

from clausedrift.schemas import (
    ChangeCategory,
    ClauseDriftItem,
    ClauseDriftReport,
    ClauseVersion,
    CorrigendumAmendment,
    EffectiveStatus,
)
from extraction.schemas import ExtractedField, StructuredTenderExtraction
from reliability.decision_engine import DecisionSummary, RequirementDecision

_PRECEDENCE_KEYWORDS = (
    "supersede",
    "superseded",
    "read as",
    "amended to",
    "shall stand modified",
    "stands revised",
    "substituted by",
    "deleted",
    "corrigendum",
)


def _categorize_change(req_id: str, old_exists: bool, new_exists: bool) -> ChangeCategory:
    if not old_exists and new_exists:
        return "NEW_REQUIREMENT"
    if old_exists and not new_exists:
        return "REMOVED_REQUIREMENT"
    if req_id.startswith("timeline."):
        return "CHANGED_DEADLINE"
    if req_id in {
        "financial.emd_amount",
        "financial.minimum_annual_turnover",
        "financial.net_worth_requirements",
        "identity.estimated_contract_value",
    }:
        return "CHANGED_THRESHOLD"
    if req_id.startswith("technical."):
        return "CHANGED_EXPERIENCE"
    if req_id.startswith("mandatory_documents."):
        return "CHANGED_CERTIFICATE"
    return "CHANGED_CONDITION"


def _has_explicit_precedence(amendment: CorrigendumAmendment, field: ExtractedField) -> bool:
    if amendment.explicit_precedence_instruction and amendment.explicit_precedence_instruction.strip():
        return True
    if amendment.corrigendum_number is not None:
        return True
    text = (field.source_text or "").lower()
    return any(kw in text for kw in _PRECEDENCE_KEYWORDS)


def _norm_val(val: Any) -> str:
    if val is None:
        return ""
    return " ".join(str(val).strip().lower().split())


def _get_scalar_field(ext: StructuredTenderExtraction, req_id: str) -> ExtractedField:
    sec_name, fname = req_id.split(".", 1)
    return getattr(getattr(ext, sec_name), fname)


class ClauseDriftEngine:
    """Detects clause drift across corrigenda and re-evaluates dependent decisions."""

    def analyze(
        self,
        original: StructuredTenderExtraction,
        corrigenda: list[CorrigendumAmendment],
        prior_decisions: DecisionSummary,
    ) -> ClauseDriftReport:
        prior_by_id = {d.requirement_id: d for d in prior_decisions.decisions}
        historical_decisions = [d.model_copy(deep=True) for d in prior_decisions.decisions]
        items: list[ClauseDriftItem] = []
        re_evaluated: list[RequirementDecision] = []
        unresolved_ids: list[str] = []
        stale_prevented = 0

        for dec in prior_decisions.decisions:
            req_id = dec.requirement_id
            orig_field = _get_scalar_field(original, req_id)
            orig_exists = orig_field.extraction_status == "EXTRACTED" and orig_field.value is not None

            history: list[ClauseVersion] = []
            if orig_exists:
                history.append(
                    ClauseVersion(
                        version_index=1,
                        document_name=orig_field.source_document or "original_tender.pdf",
                        page_number=orig_field.page_number,
                        value=orig_field.value,
                        clause_text=orig_field.source_text,
                        is_superseded=False,
                    )
                )

            # Collect all amendment touches for this requirement
            amendment_touches: list[tuple[CorrigendumAmendment, ExtractedField | None, bool]] = []
            for corr in corrigenda:
                if req_id in corr.is_deletion_notice_for:
                    amendment_touches.append((corr, None, True))
                    continue
                cf = _get_scalar_field(corr.extraction, req_id)
                if cf.extraction_status in ("EXTRACTED", "AMBIGUOUS") and (
                    cf.value is not None or cf.source_text
                ):
                    amendment_touches.append((corr, cf, False))

            if not amendment_touches:
                # Unchanged
                unchanged_dec = dec.model_copy(deep=True)
                re_evaluated.append(unchanged_dec)
                refs = (
                    [f"{orig_field.source_document} p.{orig_field.page_number}"]
                    if orig_exists and orig_field.source_document and orig_field.page_number
                    else []
                )
                items.append(
                    ClauseDriftItem(
                        requirement_id=req_id,
                        requirement_name=dec.requirement_name,
                        original_clause=orig_field.source_text,
                        new_clause=orig_field.source_text,
                        change_category="UNCHANGED",
                        previous_value=orig_field.value,
                        updated_value=orig_field.value,
                        source_page_references=refs,
                        effective_status="UNCHANGED",
                        dependent_requirements=[req_id],
                        previous_decision=prior_by_id.get(req_id),
                        re_evaluation_result=unchanged_dec,
                        clause_history=history,
                        highlight_tags=[],
                    )
                )
                continue

            # Append amendment versions to history
            for idx, (corr, cf, is_del) in enumerate(amendment_touches, start=len(history) + 1):
                if is_del:
                    history.append(
                        ClauseVersion(
                            version_index=idx,
                            document_name=corr.document_name,
                            page_number=1,
                            value=None,
                            clause_text=f"Clause '{req_id}' deleted by {corr.document_name}.",
                            is_superseded=False,
                        )
                    )
                elif cf is not None:
                    history.append(
                        ClauseVersion(
                            version_index=idx,
                            document_name=cf.source_document or corr.document_name,
                            page_number=cf.page_number,
                            value=cf.value,
                            clause_text=cf.source_text,
                            is_superseded=False,
                        )
                    )

            # Determine precedence explicitly (never blindly assume last-uploaded wins)
            precedence_clear = True
            conflict_notes: str | None = None

            # Check if multiple amendments touch the same clause without clear ordering
            if len(amendment_touches) > 1:
                nums = [c.corrigendum_number for c, _, _ in amendment_touches]
                if any(n is None for n in nums) or len(set(nums)) != len(nums):
                    # Contradictory or unnumbered multiple amendments
                    vals = {_norm_val(cf.value if cf else "__DELETED__") for _, cf, _ in amendment_touches}
                    if len(vals) > 1:
                        precedence_clear = False
                        conflict_notes = (
                            f"Multiple corrigenda modify '{req_id}' with conflicting values and unclear precedence."
                        )
                else:
                    amendment_touches.sort(key=lambda t: t[0].corrigendum_number or 0)

            last_corr, last_cf, last_is_del = amendment_touches[-1]
            if precedence_clear and not last_is_del and last_cf is not None:
                if not _has_explicit_precedence(last_corr, last_cf):
                    precedence_clear = False
                    conflict_notes = (
                        f"Amendment '{last_corr.document_name}' modifies '{req_id}' without explicit "
                        "superseding instruction or corrigendum number."
                    )

            # Mark earlier versions superseded only if precedence is clear
            if precedence_clear and len(history) > 1:
                for hv in history[:-1]:
                    hv.is_superseded = True

            refs: list[str] = []
            if orig_exists and orig_field.source_document and orig_field.page_number:
                refs.append(f"{orig_field.source_document} p.{orig_field.page_number}")
            for corr, cf, _ in amendment_touches:
                doc_n = cf.source_document if (cf and cf.source_document) else corr.document_name
                pg_n = cf.page_number if (cf and cf.page_number) else 1
                refs.append(f"{doc_n} p.{pg_n}")

            if not precedence_clear:
                effective_status: EffectiveStatus = "UNRESOLVED_PRECEDENCE"
                change_cat = _categorize_change(req_id, orig_exists, not last_is_del)
                unresolved_ids.append(req_id)
                if dec.decision == "ACCEPT":
                    stale_prevented += 1
                new_dec = RequirementDecision(
                    requirement_id=req_id,
                    requirement_name=dec.requirement_name,
                    decision="SEND_FOR_REVIEW",
                    reason=conflict_notes or "Unresolved corrigendum precedence.",
                    source_document=last_cf.source_document if last_cf else last_corr.document_name,
                    source_page=last_cf.page_number if last_cf else 1,
                    source_text=last_cf.source_text if last_cf else None,
                    supporting_document=dec.supporting_document,
                    supporting_page=dec.supporting_page,
                    supporting_text=dec.supporting_text,
                    validation_checks=list(dec.validation_checks) + ["clausedrift:UNRESOLVED_PRECEDENCE"],
                    unresolved_issues=list(dec.unresolved_issues) + [conflict_notes or "Unresolved precedence"],
                )
                tags = ["Unresolved precedence"]
                updated_val = last_cf.value if last_cf else None
                new_clause_text = last_cf.source_text if last_cf else None
            elif last_is_del:
                effective_status = "REMOVED"
                change_cat = "REMOVED_REQUIREMENT"
                if dec.decision == "ACCEPT":
                    stale_prevented += 1
                new_dec = RequirementDecision(
                    requirement_id=req_id,
                    requirement_name=dec.requirement_name,
                    decision="ABSTAIN",
                    reason=f"Requirement removed/deleted by corrigendum '{last_corr.document_name}'.",
                    source_document=last_corr.document_name,
                    source_page=1,
                    source_text=f"Deleted by {last_corr.document_name}",
                    validation_checks=list(dec.validation_checks) + ["clausedrift:REMOVED"],
                    unresolved_issues=[],
                )
                tags = ["Removed requirement", "Superseded condition"]
                updated_val = None
                new_clause_text = f"Deleted by {last_corr.document_name}"
            else:
                assert last_cf is not None
                change_cat = _categorize_change(req_id, orig_exists, True)
                same_value = orig_exists and _norm_val(orig_field.value) == _norm_val(last_cf.value)
                if same_value:
                    effective_status = "UNCHANGED"
                    new_dec = dec.model_copy(deep=True)
                    tags = []
                else:
                    effective_status = "SUPERSEDED" if orig_exists else "EFFECTIVE"
                    # Material change: prior ACCEPT is stale and MUST be re-evaluated!
                    if dec.decision == "ACCEPT":
                        stale_prevented += 1
                    tags = []
                    if change_cat == "NEW_REQUIREMENT":
                        tags.append("New requirement")
                    elif change_cat == "CHANGED_THRESHOLD":
                        tags.append("Changed threshold")
                    elif change_cat == "CHANGED_DEADLINE":
                        tags.append("Changed deadline")
                    if orig_exists:
                        tags.append("Superseded condition")

                    new_dec = RequirementDecision(
                        requirement_id=req_id,
                        requirement_name=dec.requirement_name,
                        decision="SEND_FOR_REVIEW",
                        reason=(
                            f"Material amendment in '{last_corr.document_name}' changed '{req_id}' "
                            f"from '{orig_field.value}' to '{last_cf.value}'. "
                            "Prior compliance decision requires re-verification against updated clause."
                        ),
                        source_document=last_cf.source_document or last_corr.document_name,
                        source_page=last_cf.page_number,
                        source_text=last_cf.source_text,
                        supporting_document=dec.supporting_document,
                        supporting_page=dec.supporting_page,
                        supporting_text=dec.supporting_text,
                        validation_checks=list(dec.validation_checks) + [f"clausedrift:{change_cat}"],
                        unresolved_issues=list(dec.unresolved_issues)
                        + [f"Re-verify supporting evidence against amended value '{last_cf.value}'."],
                    )
                updated_val = last_cf.value
                new_clause_text = last_cf.source_text

            re_evaluated.append(new_dec)
            items.append(
                ClauseDriftItem(
                    requirement_id=req_id,
                    requirement_name=dec.requirement_name,
                    original_clause=orig_field.source_text,
                    new_clause=new_clause_text,
                    change_category=change_cat,
                    previous_value=orig_field.value,
                    updated_value=updated_val,
                    source_page_references=refs,
                    effective_status=effective_status,
                    dependent_requirements=[req_id],
                    previous_decision=prior_by_id.get(req_id),
                    re_evaluation_result=new_dec,
                    clause_history=history,
                    highlight_tags=tags,
                    conflict_notes=conflict_notes,
                )
            )

        return ClauseDriftReport(
            original_documents=list(original.documents_processed),
            corrigendum_documents=[c.document_name for c in corrigenda],
            items=items,
            historical_decisions=historical_decisions,
            re_evaluated_decisions=re_evaluated,
            unresolved_precedence_ids=unresolved_ids,
            stale_accepts_prevented=stale_prevented,
        )

