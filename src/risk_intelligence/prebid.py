"""Pre-Bid Query Generator for ambiguous, contradictory, or unclear tender clauses."""

from __future__ import annotations

from pydantic import BaseModel

from clausedrift.schemas import ClauseDriftReport
from extraction.schemas import StructuredTenderExtraction
from reliability.decision_engine import DecisionSummary


class PreBidQuery(BaseModel):
    """Structured clarification query drafted from actual tender ambiguity."""

    requirement_id: str
    requirement_name: str
    exact_clause: str | None = None
    source_document: str | None = None
    source_page: int | None = None
    ambiguity_summary: str
    why_it_matters: str
    draft_question: str
    official_query_deadline: str | None = None
    submission_status_note: str = "Draft for bidder review — not officially submitted."


class PreBidQueryGenerator:
    """Generates pre-bid clarification questions only for genuine tender ambiguities."""

    def generate(
        self,
        extraction: StructuredTenderExtraction,
        decision_summary: DecisionSummary,
        *,
        clause_drift: ClauseDriftReport | None = None,
    ) -> list[PreBidQuery]:
        # Only include official query deadline if explicitly extracted from the tender
        clar_field = extraction.timeline.clarification_deadline
        official_deadline = (
            str(clar_field.value)
            if clar_field.extraction_status == "EXTRACTED" and clar_field.value is not None
            else None
        )

        queries: list[PreBidQuery] = []
        seen_ids: set[str] = set()

        if clause_drift is not None:
            for item in clause_drift.items:
                if item.effective_status == "UNRESOLVED_PRECEDENCE":
                    seen_ids.add(item.requirement_id)
                    queries.append(
                        PreBidQuery(
                            requirement_id=item.requirement_id,
                            requirement_name=item.requirement_name,
                            exact_clause=item.new_clause or item.original_clause,
                            source_document=(
                                item.re_evaluation_result.source_document
                                or (item.source_page_references[-1] if item.source_page_references else None)
                            ),
                            source_page=item.re_evaluation_result.source_page,
                            ambiguity_summary=item.conflict_notes or "Conflicting corrigenda without clear precedence.",
                            why_it_matters=(
                                f"Submitting against an outdated or wrong version of '{item.requirement_name}' "
                                "can lead to summary bid rejection."
                            ),
                            draft_question=(
                                f"With reference to {', '.join(item.source_page_references)}, please clarify which "
                                f"clause/value governs '{item.requirement_name}' ({item.previous_value} vs {item.updated_value})."
                            ),
                            official_query_deadline=official_deadline,
                        )
                    )

        for dec in decision_summary.decisions:
            if dec.requirement_id in seen_ids:
                continue
            if dec.decision != "SEND_FOR_REVIEW":
                continue
            # Only generate a pre-bid query if the ambiguity originates in the tender itself
            if not dec.source_document or not (dec.source_text or "").strip():
                continue
            # Skip pure bidder-side missing certificate issues unless tender clause itself is unclear
            if any("missing supporting" in u.lower() or "no supporting" in u.lower() for u in dec.unresolved_issues) and len(dec.unresolved_issues) == 1:
                continue

            ambiguity = "; ".join(dec.unresolved_issues) if dec.unresolved_issues else dec.reason
            queries.append(
                PreBidQuery(
                    requirement_id=dec.requirement_id,
                    requirement_name=dec.requirement_name,
                    exact_clause=dec.source_text,
                    source_document=dec.source_document,
                    source_page=dec.source_page,
                    ambiguity_summary=ambiguity,
                    why_it_matters=(
                        f"Unclear '{dec.requirement_name}' criteria may cause subjective evaluation or disqualification."
                    ),
                    draft_question=(
                        f"Regarding '{dec.requirement_name}' on {dec.source_document} (page {dec.source_page}), "
                        f"quoted as \"{dec.source_text}\", kindly clarify the exact binding requirement for bidders."
                    ),
                    official_query_deadline=official_deadline,
                )
            )

        return queries

