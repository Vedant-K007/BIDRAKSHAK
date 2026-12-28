"""Phase 5 tests for ClauseDrift corrigendum and amendment intelligence."""

from __future__ import annotations

from clausedrift.engine import ClauseDriftEngine
from clausedrift.schemas import CorrigendumAmendment
from extraction.schemas import ExtractedField, StructuredTenderExtraction
from patram.config import PatramConfig
from reliability.decision_engine import ZeroSilentErrorsEngine


def _make_original() -> StructuredTenderExtraction:
    ext = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["original_tender.pdf"],
    )
    ext.identity.tender_reference_number = ExtractedField(
        value="GEM/2026/B/00421",
        source_document="original_tender.pdf",
        page_number=1,
        source_text="Tender Reference No.: GEM/2026/B/00421",
        extraction_status="EXTRACTED",
    )
    ext.timeline.submission_deadline = ExtractedField(
        value="15-01-2027 at 15:00 HRS IST",
        source_document="original_tender.pdf",
        page_number=1,
        source_text="Bid Submission Deadline: 15-01-2027 at 15:00 HRS IST",
        extraction_status="EXTRACTED",
    )
    ext.financial.emd_amount = ExtractedField(
        value="INR 2,50,000",
        source_document="original_tender.pdf",
        page_number=1,
        source_text="EMD Amount: INR 2,50,000",
        extraction_status="EXTRACTED",
    )
    ext.financial.minimum_annual_turnover = ExtractedField(
        value="INR 1.50 Crore",
        source_document="original_tender.pdf",
        page_number=2,
        source_text="Minimum Annual Turnover: INR 1.50 Crore",
        extraction_status="EXTRACTED",
    )
    return ext


def _get_item(report, req_id: str):
    return next(i for i in report.items if i.requirement_id == req_id)


def test_multiple_numbered_amendments_prevent_stale_accept_and_keep_history() -> None:
    original = _make_original()
    prior = ZeroSilentErrorsEngine(PatramConfig()).evaluate(original, original.model_copy(deep=True))
    assert any(d.requirement_id == "financial.emd_amount" and d.decision == "ACCEPT" for d in prior.decisions)

    corr1_ext = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["corrigendum_1.pdf"],
    )
    corr1_ext.financial.emd_amount = ExtractedField(
        value="INR 3,00,000",
        source_document="corrigendum_1.pdf",
        page_number=1,
        source_text="Corrigendum 1: EMD Amount stands revised to INR 3,00,000.",
        extraction_status="EXTRACTED",
    )

    corr2_ext = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["corrigendum_2.pdf"],
    )
    corr2_ext.financial.emd_amount = ExtractedField(
        value="INR 4,00,000",
        source_document="corrigendum_2.pdf",
        page_number=1,
        source_text="Corrigendum 2: EMD Amount shall be read as INR 4,00,000.",
        extraction_status="EXTRACTED",
    )

    report = ClauseDriftEngine().analyze(
        original,
        [
            CorrigendumAmendment(document_name="corrigendum_1.pdf", corrigendum_number=1, extraction=corr1_ext),
            CorrigendumAmendment(document_name="corrigendum_2.pdf", corrigendum_number=2, extraction=corr2_ext),
        ],
        prior,
    )

    emd_item = _get_item(report, "financial.emd_amount")
    assert emd_item.change_category == "CHANGED_THRESHOLD"
    assert emd_item.effective_status == "SUPERSEDED"
    assert emd_item.previous_value == "INR 2,50,000"
    assert emd_item.updated_value == "INR 4,00,000"
    assert len(emd_item.clause_history) == 3
    assert emd_item.clause_history[0].is_superseded is True
    assert emd_item.clause_history[1].is_superseded is True
    assert emd_item.clause_history[2].is_superseded is False
    # Stale ACCEPT prevented!
    assert emd_item.previous_decision is not None
    assert emd_item.previous_decision.decision == "ACCEPT"
    assert emd_item.re_evaluation_result.decision == "SEND_FOR_REVIEW"
    assert report.stale_accepts_prevented >= 1

    # Unchanged clause remains ACCEPT
    ref_item = _get_item(report, "identity.tender_reference_number")
    assert ref_item.change_category == "UNCHANGED"
    assert ref_item.effective_status == "UNCHANGED"
    assert ref_item.re_evaluation_result.decision == "ACCEPT"

    # Historical decisions preserved separately
    assert len(report.historical_decisions) == len(prior.decisions)


def test_contradictory_amendments_without_precedence_route_to_review() -> None:
    original = _make_original()
    prior = ZeroSilentErrorsEngine(PatramConfig()).evaluate(original, original.model_copy(deep=True))

    c_a = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["amendment_a.pdf"],
    )
    c_a.timeline.submission_deadline = ExtractedField(
        value="20-01-2027 at 15:00 HRS IST",
        source_document="amendment_a.pdf",
        page_number=1,
        source_text="Submission Deadline: 20-01-2027 at 15:00 HRS IST",
        extraction_status="EXTRACTED",
    )

    c_b = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["amendment_b.pdf"],
    )
    c_b.timeline.submission_deadline = ExtractedField(
        value="25-01-2027 at 15:00 HRS IST",
        source_document="amendment_b.pdf",
        page_number=1,
        source_text="Submission Deadline: 25-01-2027 at 15:00 HRS IST",
        extraction_status="EXTRACTED",
    )

    report = ClauseDriftEngine().analyze(
        original,
        [
            CorrigendumAmendment(document_name="amendment_a.pdf", extraction=c_a),
            CorrigendumAmendment(document_name="amendment_b.pdf", extraction=c_b),
        ],
        prior,
    )
    dl = _get_item(report, "timeline.submission_deadline")
    assert dl.effective_status == "UNRESOLVED_PRECEDENCE"
    assert dl.re_evaluation_result.decision == "SEND_FOR_REVIEW"
    assert "Unresolved precedence" in dl.highlight_tags
    assert "timeline.submission_deadline" in report.unresolved_precedence_ids


def test_missing_original_clause_added_and_clause_removed() -> None:
    original = _make_original()
    prior = ZeroSilentErrorsEngine(PatramConfig()).evaluate(original, original.model_copy(deep=True))

    corr_ext = StructuredTenderExtraction(
        is_synthetic_fixture=True,
        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
        documents_processed=["corrigendum_1.pdf"],
    )
    corr_ext.financial.net_worth_requirements = ExtractedField(
        value="INR 50,00,000",
        source_document="corrigendum_1.pdf",
        page_number=1,
        source_text="Corrigendum 1: Positive Net Worth of at least INR 50,00,000 is added.",
        extraction_status="EXTRACTED",
    )

    report = ClauseDriftEngine().analyze(
        original,
        [
            CorrigendumAmendment(
                document_name="corrigendum_1.pdf",
                corrigendum_number=1,
                is_deletion_notice_for=["financial.minimum_annual_turnover"],
                extraction=corr_ext,
            )
        ],
        prior,
    )

    added = _get_item(report, "financial.net_worth_requirements")
    assert added.change_category == "NEW_REQUIREMENT"
    assert added.effective_status == "EFFECTIVE"
    assert "New requirement" in added.highlight_tags
    assert added.re_evaluation_result.decision == "SEND_FOR_REVIEW"

    removed = _get_item(report, "financial.minimum_annual_turnover")
    assert removed.change_category == "REMOVED_REQUIREMENT"
    assert removed.effective_status == "REMOVED"
    assert "Removed requirement" in removed.highlight_tags
    assert removed.re_evaluation_result.decision == "ABSTAIN"

