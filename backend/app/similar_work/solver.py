"""Deterministic Similar-Work Solver evaluating certificates against exact tender criteria."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from extraction.normalizers import normalize_indian_currency, normalize_tender_date
from similar_work.schemas import (
    CertificateEvaluation,
    CertificateQualificationStatus,
    ExperienceCriteria,
    ProjectCertificate,
    SimilarWorkAssessment,
)


def _resolve_value_inr(raw: str | None, explicit_inr: float | None) -> float | None:
    if explicit_inr is not None:
        return explicit_inr
    if raw:
        return normalize_indian_currency(raw).amount_inr
    return None


def _resolve_date(raw: str | None) -> date | None:
    if not raw:
        return None
    parsed = normalize_tender_date(raw)
    if not parsed.iso_date:
        return None
    return datetime.strptime(parsed.iso_date, "%Y-%m-%d").date()


def _resolve_window(
    criteria: ExperienceCriteria,
    reference_date: date,
) -> tuple[date | None, date | None]:
    if criteria.window_start_date or criteria.window_end_date:
        return criteria.window_start_date, criteria.window_end_date or reference_date
    if criteria.date_window_years is not None:
        start = reference_date - timedelta(days=365 * criteria.date_window_years)
        return start, reference_date
    return None, None


class SimilarWorkSolver:
    """Evaluates submitted project certificates against exact tender experience rules."""

    def evaluate(
        self,
        criteria: ExperienceCriteria,
        certificates: list[ProjectCertificate],
        *,
        reference_date: date | None = None,
    ) -> SimilarWorkAssessment:
        ref_date = reference_date or date.today()
        req_value_inr = _resolve_value_inr(
            criteria.required_project_value_raw, criteria.required_project_value_inr
        )
        win_start, win_end = _resolve_window(criteria, ref_date)

        if not certificates:
            return SimilarWorkAssessment(
                overall_status="ABSTAIN",
                decision="ABSTAIN",
                qualifying_project_count=0,
                required_project_count=criteria.required_project_count,
                aggregation_allowed=criteria.aggregation_allowed,
                reason="No project completion certificates or work orders were submitted.",
                unresolved_issues=["Missing project completion certificates."],
            )

        evals: list[CertificateEvaluation] = []
        for cert in certificates:
            evals.append(
                self._evaluate_single(
                    cert=cert,
                    criteria=criteria,
                    req_value_inr=req_value_inr,
                    win_start=win_start,
                    win_end=win_end,
                )
            )

        qualified = [e for e in evals if e.qualification_status == "QUALIFIED"]
        review_needed = [e for e in evals if e.qualification_status == "SEND_FOR_REVIEW"]
        abstained = [e for e in evals if e.qualification_status == "ABSTAIN"]

        # Check if criteria itself is missing critical thresholds
        if criteria.required_project_count is None or req_value_inr is None:
            return SimilarWorkAssessment(
                overall_status="ABSTAIN",
                decision="ABSTAIN",
                qualifying_project_count=len(qualified),
                required_project_count=criteria.required_project_count,
                aggregation_allowed=criteria.aggregation_allowed,
                certificate_evaluations=evals,
                reason="Tender experience criteria is missing required project count or project value.",
                unresolved_issues=["Incomplete tender experience criteria."],
            )

        # Case 1: Individual qualifying projects meet count
        if len(qualified) >= criteria.required_project_count:
            return SimilarWorkAssessment(
                overall_status="QUALIFIED",
                decision="ACCEPT",
                qualifying_project_count=len(qualified),
                required_project_count=criteria.required_project_count,
                aggregation_allowed=criteria.aggregation_allowed,
                aggregation_applied=False,
                certificate_evaluations=evals,
                reason=(
                    f"{len(qualified)} submitted project(s) individually satisfy the tender requirement "
                    f"(required: {criteria.required_project_count} project(s) >= {criteria.required_project_value_raw})."
                ),
            )

        # Case 2: Check if aggregation is explicitly permitted for value shortfall
        # Only eligible certificates that passed completion, date window, and similarity
        eligible_for_agg = [
            (cert, ev)
            for cert, ev in zip(certificates, evals)
            if ev.qualification_status in ("QUALIFIED", "NOT_QUALIFIED")
            and "completion_status" in ev.checks_passed
            and "date_window" in ev.checks_passed
            and "similarity" in ev.checks_passed
        ]
        if criteria.aggregation_allowed is True and eligible_for_agg:
            total_val = sum(
                _resolve_value_inr(c.extracted_value_raw, c.extracted_value_inr) or 0.0
                for c, _ in eligible_for_agg
            )
            if total_val >= req_value_inr and len(eligible_for_agg) >= criteria.required_project_count:
                return SimilarWorkAssessment(
                    overall_status="QUALIFIED",
                    decision="ACCEPT",
                    qualifying_project_count=len(eligible_for_agg),
                    required_project_count=criteria.required_project_count,
                    combined_qualifying_value_inr=round(total_val, 2),
                    aggregation_allowed=True,
                    aggregation_applied=True,
                    certificate_evaluations=evals,
                    reason=(
                        f"Tender explicitly permits aggregation; {len(eligible_for_agg)} eligible projects "
                        f"combine to INR {total_val:,.2f} >= required INR {req_value_inr:,.2f}."
                    ),
                )

        # Case 3: Ambiguity / review needed on certificates
        if review_needed:
            return SimilarWorkAssessment(
                overall_status="SEND_FOR_REVIEW",
                decision="SEND_FOR_REVIEW",
                qualifying_project_count=len(qualified),
                required_project_count=criteria.required_project_count,
                aggregation_allowed=criteria.aggregation_allowed,
                certificate_evaluations=evals,
                reason=(
                    f"Only {len(qualified)} of {criteria.required_project_count} required project(s) "
                    "clearly qualified; remaining certificate(s) have ambiguous similarity or conditions requiring review."
                ),
                unresolved_issues=[
                    issue for e in review_needed for issue in (e.unresolved_issues or [e.reason])
                ],
            )

        # Case 4: Missing evidence on certificates
        if abstained and not qualified:
            return SimilarWorkAssessment(
                overall_status="ABSTAIN",
                decision="ABSTAIN",
                qualifying_project_count=len(qualified),
                required_project_count=criteria.required_project_count,
                aggregation_allowed=criteria.aggregation_allowed,
                certificate_evaluations=evals,
                reason="Required certificate values or dates are missing; cannot determine qualification.",
                unresolved_issues=[e.reason for e in abstained],
            )

        # Case 5: Definite shortfall (count, value, expired window, incomplete, or prohibited aggregation)
        agg_note = (
            " Aggregation is not permitted by the tender."
            if criteria.aggregation_allowed is False
            else " Aggregation is not assumed because tender does not explicitly permit it."
            if criteria.aggregation_allowed is None
            else ""
        )
        return SimilarWorkAssessment(
            overall_status="NOT_QUALIFIED",
            decision="SEND_FOR_REVIEW",
            qualifying_project_count=len(qualified),
            required_project_count=criteria.required_project_count,
            aggregation_allowed=criteria.aggregation_allowed,
            certificate_evaluations=evals,
            reason=(
                f"Qualified projects ({len(qualified)}) below required ({criteria.required_project_count})."
                + agg_note
            ),
            unresolved_issues=[e.reason for e in evals if e.qualification_status != "QUALIFIED"],
        )

    def _evaluate_single(
        self,
        *,
        cert: ProjectCertificate,
        criteria: ExperienceCriteria,
        req_value_inr: float | None,
        win_start: date | None,
        win_end: date | None,
    ) -> CertificateEvaluation:
        passed: list[str] = []
        failed: list[str] = []
        unresolved: list[str] = []

        # 1. Completion status
        if cert.completion_status == "UNKNOWN":
            unresolved.append("Completion status is missing/unknown (never inferred).")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="ABSTAIN",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason="Completion status is not stated on certificate; abstaining.",
                checks_passed=passed,
                checks_failed=failed,
                unresolved_issues=unresolved,
            )

        if cert.completion_status in ("ONGOING", "INCOMPLETE") and criteria.require_completed and not criteria.allow_ongoing:
            failed.append("completion_status")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="NOT_QUALIFIED",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason=f"Project status is {cert.completion_status}; tender requires completed work.",
                checks_passed=passed,
                checks_failed=failed,
            )
        passed.append("completion_status")

        # 2. Completion date & date window
        if win_start is not None or win_end is not None:
            comp_date = _resolve_date(cert.completion_date_raw)
            if comp_date is None:
                unresolved.append("Completion date missing or unparseable (never inferred).")
                return CertificateEvaluation(
                    certificate_id=cert.certificate_id,
                    project_name=cert.project_name,
                    extracted_value=cert.extracted_value_raw,
                    completion_date=cert.completion_date_raw,
                    qualification_status="ABSTAIN",
                    exact_tender_condition=criteria.exact_tender_clause,
                    supporting_document=cert.supporting_document,
                    supporting_page=cert.supporting_page,
                    reason="Completion date is missing/unparseable while tender specifies a date window.",
                    checks_passed=passed,
                    checks_failed=failed,
                    unresolved_issues=unresolved,
                )
            if (win_start and comp_date < win_start) or (win_end and comp_date > win_end):
                failed.append("date_window")
                return CertificateEvaluation(
                    certificate_id=cert.certificate_id,
                    project_name=cert.project_name,
                    extracted_value=cert.extracted_value_raw,
                    completion_date=cert.completion_date_raw,
                    qualification_status="NOT_QUALIFIED",
                    exact_tender_condition=criteria.exact_tender_clause,
                    supporting_document=cert.supporting_document,
                    supporting_page=cert.supporting_page,
                    reason=f"Completion date {comp_date.isoformat()} falls outside tender window ({win_start} to {win_end}).",
                    checks_passed=passed,
                    checks_failed=failed,
                )
        passed.append("date_window")

        # 3. Work similarity (strictly from tender's definition, never general knowledge)
        if cert.similarity_assessment == "NO_MATCH":
            failed.append("similarity")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="NOT_QUALIFIED",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason="Project scope does not match the tender's similar-work definition.",
                checks_passed=passed,
                checks_failed=failed,
            )

        if cert.similarity_assessment == "AMBIGUOUS" or not criteria.similarity_definition:
            unresolved.append("Work similarity is ambiguous or tender definition is unclear.")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="SEND_FOR_REVIEW",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason="Similar-work match is ambiguous; human review required.",
                checks_passed=passed,
                checks_failed=failed,
                unresolved_issues=unresolved,
            )

        if cert.similarity_assessment is None:
            desc = (cert.project_description or "").lower()
            if not desc or not criteria.similarity_keywords:
                unresolved.append("Cannot verify similarity without explicit project description and tender keywords.")
                return CertificateEvaluation(
                    certificate_id=cert.certificate_id,
                    project_name=cert.project_name,
                    extracted_value=cert.extracted_value_raw,
                    completion_date=cert.completion_date_raw,
                    qualification_status="SEND_FOR_REVIEW",
                    exact_tender_condition=criteria.exact_tender_clause,
                    supporting_document=cert.supporting_document,
                    supporting_page=cert.supporting_page,
                    reason="Insufficient explicit similarity keywords; routed for human review.",
                    checks_passed=passed,
                    checks_failed=failed,
                    unresolved_issues=unresolved,
                )
            if not any(kw.lower() in desc for kw in criteria.similarity_keywords):
                unresolved.append(
                    f"Project description '{cert.project_description}' does not explicitly contain tender keywords {criteria.similarity_keywords}."
                )
                return CertificateEvaluation(
                    certificate_id=cert.certificate_id,
                    project_name=cert.project_name,
                    extracted_value=cert.extracted_value_raw,
                    completion_date=cert.completion_date_raw,
                    qualification_status="SEND_FOR_REVIEW",
                    exact_tender_condition=criteria.exact_tender_clause,
                    supporting_document=cert.supporting_document,
                    supporting_page=cert.supporting_page,
                    reason="Project description does not explicitly match tender similarity keywords; routed for review.",
                    checks_passed=passed,
                    checks_failed=failed,
                    unresolved_issues=unresolved,
                )
        passed.append("similarity")

        # 4. Project value
        cert_val_inr = _resolve_value_inr(cert.extracted_value_raw, cert.extracted_value_inr)
        if cert_val_inr is None:
            unresolved.append("Project value is missing or unparseable (never fabricated).")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="ABSTAIN",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason="Project value is missing or unparseable; abstaining.",
                checks_passed=passed,
                checks_failed=failed,
                unresolved_issues=unresolved,
            )

        if req_value_inr is not None and cert_val_inr < req_value_inr:
            failed.append("project_value")
            return CertificateEvaluation(
                certificate_id=cert.certificate_id,
                project_name=cert.project_name,
                extracted_value=cert.extracted_value_raw,
                completion_date=cert.completion_date_raw,
                qualification_status="NOT_QUALIFIED",
                exact_tender_condition=criteria.exact_tender_clause,
                supporting_document=cert.supporting_document,
                supporting_page=cert.supporting_page,
                reason=(
                    f"Extracted value {cert.extracted_value_raw} (INR {cert_val_inr:,.2f}) is below "
                    f"required {criteria.required_project_value_raw} (INR {req_value_inr:,.2f})."
                ),
                checks_passed=passed,
                checks_failed=failed,
            )
        passed.append("project_value")

        return CertificateEvaluation(
            certificate_id=cert.certificate_id,
            project_name=cert.project_name,
            extracted_value=cert.extracted_value_raw,
            completion_date=cert.completion_date_raw,
            qualification_status="QUALIFIED",
            exact_tender_condition=criteria.exact_tender_clause,
            supporting_document=cert.supporting_document,
            supporting_page=cert.supporting_page,
            reason="Certificate satisfies completion status, date window, similarity, and project value.",
            checks_passed=passed,
        )

