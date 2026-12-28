"""Phase 6 tests for Similar-Work Solver covering all required qualification scenarios."""

from __future__ import annotations

from datetime import date

from similar_work.schemas import ExperienceCriteria, ProjectCertificate
from similar_work.solver import SimilarWorkSolver

_REF_DATE = date(2026, 12, 28)


def _criteria(**overrides: object) -> ExperienceCriteria:
    defaults: dict[str, object] = {
        "exact_tender_clause": "At least 2 completed IT hardware supply orders each >= INR 40,00,000 in the last 5 years.",
        "source_document": "tender.pdf",
        "source_page": 1,
        "required_project_count": 2,
        "required_project_value_raw": "INR 40,00,000",
        "similarity_definition": "IT hardware supply orders",
        "similarity_keywords": ["it hardware", "workstation", "desktop"],
        "require_completed": True,
        "allow_ongoing": False,
        "date_window_years": 5,
        "aggregation_allowed": None,
    }
    defaults.update(overrides)
    return ExperienceCriteria(**defaults)  # type: ignore[arg-type]


def _cert(cid: str, **overrides: object) -> ProjectCertificate:
    defaults: dict[str, object] = {
        "certificate_id": cid,
        "project_name": f"Project {cid}",
        "supporting_document": f"{cid}.pdf",
        "supporting_page": 1,
        "source_text": f"Completed IT hardware supply for {cid}",
        "extracted_value_raw": "INR 45,00,000",
        "completion_date_raw": "15-06-2025",
        "completion_status": "COMPLETED",
        "project_description": "Supply and installation of desktop workstations (IT hardware)",
    }
    defaults.update(overrides)
    return ProjectCertificate(**defaults)  # type: ignore[arg-type]


def test_single_qualifying_project() -> None:
    crit = _criteria(required_project_count=1)
    res = SimilarWorkSolver().evaluate(crit, [_cert("P1")], reference_date=_REF_DATE)
    assert res.overall_status == "QUALIFIED"
    assert res.decision == "ACCEPT"
    assert res.qualifying_project_count == 1


def test_multiple_qualifying_projects() -> None:
    crit = _criteria(required_project_count=2)
    res = SimilarWorkSolver().evaluate(crit, [_cert("P1"), _cert("P2")], reference_date=_REF_DATE)
    assert res.overall_status == "QUALIFIED"
    assert res.decision == "ACCEPT"
    assert res.qualifying_project_count == 2


def test_insufficient_project_value() -> None:
    crit = _criteria(required_project_count=1)
    res = SimilarWorkSolver().evaluate(
        crit, [_cert("P1", extracted_value_raw="INR 25,00,000")], reference_date=_REF_DATE
    )
    assert res.overall_status == "NOT_QUALIFIED"
    assert res.certificate_evaluations[0].qualification_status == "NOT_QUALIFIED"


def test_insufficient_project_count() -> None:
    crit = _criteria(required_project_count=2)
    res = SimilarWorkSolver().evaluate(crit, [_cert("P1")], reference_date=_REF_DATE)
    assert res.overall_status == "NOT_QUALIFIED"
    assert res.qualifying_project_count == 1


def test_expired_date_window() -> None:
    crit = _criteria(required_project_count=1, date_window_years=5)
    old_cert = _cert("P_OLD", completion_date_raw="10-01-2020")
    res = SimilarWorkSolver().evaluate(crit, [old_cert], reference_date=_REF_DATE)
    assert res.overall_status == "NOT_QUALIFIED"
    assert "date_window" in res.certificate_evaluations[0].checks_failed


def test_incomplete_certificate_and_missing_evidence() -> None:
    crit = _criteria(required_project_count=1)
    ongoing = _cert("P_ONGOING", completion_status="ONGOING")
    res1 = SimilarWorkSolver().evaluate(crit, [ongoing], reference_date=_REF_DATE)
    assert res1.overall_status == "NOT_QUALIFIED"
    assert "completion_status" in res1.certificate_evaluations[0].checks_failed

    missing_date = _cert("P_NODATE", completion_date_raw=None)
    res2 = SimilarWorkSolver().evaluate(crit, [missing_date], reference_date=_REF_DATE)
    assert res2.overall_status == "ABSTAIN"
    assert res2.decision == "ABSTAIN"


def test_ambiguous_similarity_routes_to_review() -> None:
    crit = _criteria(required_project_count=1)
    ambig = _cert(
        "P_AMBIG",
        project_description="Office networking and cabling infrastructure",
        similarity_assessment="AMBIGUOUS",
    )
    res = SimilarWorkSolver().evaluate(crit, [ambig], reference_date=_REF_DATE)
    assert res.overall_status == "SEND_FOR_REVIEW"
    assert res.decision == "SEND_FOR_REVIEW"


def test_prohibited_vs_allowed_aggregation() -> None:
    c1 = _cert("P1", extracted_value_raw="INR 25,00,000")
    c2 = _cert("P2", extracted_value_raw="INR 25,00,000")

    # Unstated aggregation -> NEVER assume allowed
    crit_unstated = _criteria(required_project_count=2, aggregation_allowed=None)
    res_unstated = SimilarWorkSolver().evaluate(crit_unstated, [c1, c2], reference_date=_REF_DATE)
    assert res_unstated.overall_status == "NOT_QUALIFIED"
    assert res_unstated.aggregation_applied is False

    # Explicitly prohibited aggregation
    crit_prohibited = _criteria(required_project_count=2, aggregation_allowed=False)
    res_prohibited = SimilarWorkSolver().evaluate(crit_prohibited, [c1, c2], reference_date=_REF_DATE)
    assert res_prohibited.overall_status == "NOT_QUALIFIED"
    assert res_prohibited.aggregation_applied is False

    # Explicitly allowed aggregation
    crit_allowed = _criteria(required_project_count=2, aggregation_allowed=True)
    res_allowed = SimilarWorkSolver().evaluate(crit_allowed, [c1, c2], reference_date=_REF_DATE)
    assert res_allowed.overall_status == "QUALIFIED"
    assert res_allowed.decision == "ACCEPT"
    assert res_allowed.aggregation_applied is True
    assert res_allowed.combined_qualifying_value_inr == 5000000.0

