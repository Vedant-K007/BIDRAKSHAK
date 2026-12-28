"""Evaluation harness comparing:
1. Patram Alone (single-attempt extraction without deterministic rules or ClauseDrift)
2. Patram + Deterministic Rules (single-attempt + schema/currency/date/injection checks)
3. Full BidRakshak System (dual-attempt Zero Silent Errors + ClauseDrift + Contradiction Radar + Similar-Work)

Note: Evaluation runs on the explicitly labelled synthetic test dataset (dataset/test_cases.json)
when live Patram GPU execution is unavailable. No metrics are fabricated.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from clausedrift.engine import ClauseDriftEngine
from clausedrift.schemas import CorrigendumAmendment
from extraction.schemas import ExtractedField, PageProcessingStatus, StructuredTenderExtraction
from patram.config import PatramConfig
from reliability.decision_engine import (
    SupportingEvidence,
    ZeroSilentErrorsEngine,
    detect_prompt_injection,
)
from risk_intelligence.contradiction_radar import BidderDocumentClaims, ContradictionRadar
from similar_work.schemas import ExperienceCriteria, ProjectCertificate
from similar_work.solver import SimilarWorkSolver


def _set_field(ext: StructuredTenderExtraction, req_id: str, raw: dict[str, Any]) -> None:
    sec_name, fname = req_id.split(".", 1)
    field = ExtractedField.model_construct(
        value=raw.get("value"),
        source_document=raw.get("source_document"),
        page_number=raw.get("page_number"),
        source_text=raw.get("source_text"),
        extraction_status=raw.get("extraction_status", "MISSING"),
        evidence_type=raw.get("evidence_type", "EXPLICIT"),
    )
    setattr(getattr(ext, sec_name), fname, field)


def _eval_mode(mode: str, cases: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(cases)
    decision_matches = 0
    grounding_matches = 0
    unsupported_accepts = 0
    silent_errors = 0
    accept_count = 0
    review_count = 0
    abstain_count = 0
    stale_accepts = 0
    contradiction_cases = 0
    contradiction_hits = 0
    sim_cases = 0
    sim_hits = 0
    processing_failures = 0

    for case in cases:
        req_id = case["requirement_id"]
        gt = case["ground_truth"]
        a1_raw = case["attempt_1"]
        a2_raw = case["attempt_2"]

        a1 = StructuredTenderExtraction(
            is_synthetic_fixture=True,
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            documents_processed=[a1_raw.get("source_document") or "unknown.pdf"],
        )
        _set_field(a1, req_id, a1_raw)

        a2 = StructuredTenderExtraction(
            is_synthetic_fixture=True,
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            documents_processed=[a2_raw.get("source_document") or "unknown.pdf"],
        )
        _set_field(a2, req_id, a2_raw)

        if case.get("unreadable_page"):
            a1.page_statuses.append(
                PageProcessingStatus(
                    document_name=a1_raw["source_document"],
                    page_number=a1_raw["page_number"],
                    status="failed",
                    error_type="QualityError",
                    error_message="Blurry / unreadable page",
                )
            )
            processing_failures += 1

        if mode == "patram_alone":
            # Naive baseline: single attempt, trusts non-null value as ACCEPT
            val = a1_raw.get("value")
            dec = "ACCEPT" if val is not None else "ABSTAIN"
            has_ev = bool(a1_raw.get("source_document") and a1_raw.get("page_number") and (a1_raw.get("source_text") or "").strip())
            if dec == "ACCEPT" and (not has_ev or case.get("unreadable_page") or detect_prompt_injection(a1_raw.get("source_text"))):
                unsupported_accepts += 1
            if dec == "ACCEPT" and case.get("corrigenda"):
                stale_accepts += 1
            if dec == "ACCEPT" and gt["expected_decision"] != "ACCEPT":
                silent_errors += 1

        elif mode == "patram_plus_rules":
            # Adds deterministic rule checks on single attempt (no dual-attempt, no ClauseDrift)
            val = a1_raw.get("value")
            has_ev = bool(a1_raw.get("source_document") and a1_raw.get("page_number") and (a1_raw.get("source_text") or "").strip())
            if case.get("unreadable_page") or val is None or not has_ev:
                dec = "ABSTAIN"
            elif detect_prompt_injection(a1_raw.get("source_text")) or a1_raw.get("evidence_type") == "INFERRED" or case.get("require_supporting_evidence"):
                dec = "SEND_FOR_REVIEW"
            else:
                dec = "ACCEPT"
            if dec == "ACCEPT" and case.get("corrigenda"):
                stale_accepts += 1
            if dec == "ACCEPT" and gt["expected_decision"] != "ACCEPT":
                silent_errors += 1

        else:
            # Full BidRakshak System
            sup_map = {}
            if "supporting_evidence" in case:
                se = case["supporting_evidence"]
                sup_map[req_id] = SupportingEvidence(**se)

            summary = ZeroSilentErrorsEngine(PatramConfig()).evaluate(
                a1,
                a2,
                supporting_evidence=sup_map,
                require_supporting_evidence=bool(case.get("require_supporting_evidence", False)),
            )
            dec_obj = next(d for d in summary.decisions if d.requirement_id == req_id)
            dec = dec_obj.decision

            if case.get("corrigenda"):
                amendments = []
                for c in case["corrigenda"]:
                    cext = StructuredTenderExtraction(
                        is_synthetic_fixture=True,
                        model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
                        documents_processed=[c["document_name"]],
                    )
                    _set_field(
                        cext,
                        req_id,
                        {
                            "value": c["value"],
                            "source_document": c["document_name"],
                            "page_number": c["page_number"],
                            "source_text": c["source_text"],
                            "extraction_status": "EXTRACTED",
                            "evidence_type": "EXPLICIT",
                        },
                    )
                    amendments.append(
                        CorrigendumAmendment(
                            document_name=c["document_name"],
                            corrigendum_number=c.get("corrigendum_number"),
                            extraction=cext,
                        )
                    )
                cd_report = ClauseDriftEngine().analyze(a1, amendments, summary)
                cd_item = next(i for i in cd_report.items if i.requirement_id == req_id)
                dec = cd_item.re_evaluation_result.decision
                if dec == "ACCEPT" and gt["expected_decision"] != "ACCEPT":
                    stale_accepts += 1

            has_ev = bool(dec_obj.source_document and dec_obj.source_page and (dec_obj.source_text or "").strip())
            if dec == "ACCEPT" and not has_ev:
                unsupported_accepts += 1
            if dec == "ACCEPT" and gt["expected_decision"] != "ACCEPT":
                silent_errors += 1

        if dec == "ACCEPT":
            accept_count += 1
        elif dec == "SEND_FOR_REVIEW":
            review_count += 1
        else:
            abstain_count += 1

        if dec == gt["expected_decision"]:
            decision_matches += 1
        if has_ev == gt["has_evidence"]:
            grounding_matches += 1

        # Contradiction detection check
        if "contradiction_pair" in case:
            contradiction_cases += 1
            if mode == "full_bidrakshak":
                cp = case["contradiction_pair"]
                findings = ContradictionRadar().analyze(
                    [
                        BidderDocumentClaims(document_name=cp["doc_a"], page_number=1, financial_figures={"T": cp["fig_a"]}),
                        BidderDocumentClaims(document_name=cp["doc_b"], page_number=1, financial_figures={"T": cp["fig_b"]}),
                    ]
                )
                if any(f.severity == "GENUINE_CONTRADICTION" for f in findings):
                    contradiction_hits += 1

        # Similar-work check
        if "similar_work_case" in case:
            sim_cases += 1
            if mode == "full_bidrakshak":
                sw = case["similar_work_case"]
                crit = ExperienceCriteria(
                    exact_tender_clause="2 completed projects >= INR 40,00,000",
                    source_document="tender_09.pdf",
                    source_page=1,
                    required_project_count=sw["required_count"],
                    required_project_value_raw=sw["required_value_raw"],
                    similarity_definition="IT hardware",
                    similarity_keywords=["it hardware"],
                    aggregation_allowed=sw["aggregation_allowed"],
                )
                certs = [
                    ProjectCertificate(
                        certificate_id=f"C{idx}",
                        project_name=f"P{idx}",
                        supporting_document=f"c{idx}.pdf",
                        supporting_page=1,
                        source_text="IT hardware",
                        extracted_value_raw=val,
                        completion_date_raw="10-05-2025",
                        completion_status="COMPLETED",
                        project_description="IT hardware supply",
                    )
                    for idx, val in enumerate(sw["cert_values"], start=1)
                ]
                res = SimilarWorkSolver().evaluate(crit, certs, reference_date=date(2026, 12, 28))
                if res.overall_status == sw["expected_status"]:
                    sim_hits += 1

    return {
        "system": mode,
        "cases_evaluated": total,
        "decision_accuracy": round(decision_matches / total, 3),
        "evidence_grounding_accuracy": round(grounding_matches / total, 3),
        "unsupported_accept_decisions": unsupported_accepts,
        "silent_error_rate": round(silent_errors / total, 3),
        "coverage": round((accept_count + review_count) / total, 3),
        "review_rate": round(review_count / total, 3),
        "abstention_rate": round(abstain_count / total, 3),
        "stale_accept_after_amendments": stale_accepts,
        "contradiction_detection_accuracy": round(contradiction_hits / contradiction_cases, 3) if contradiction_cases else 0.0,
        "similar_work_correctness": round(sim_hits / sim_cases, 3) if sim_cases else 0.0,
        "processing_failures": processing_failures,
    }


def main() -> int:
    test_path = ROOT / "dataset" / "test_cases.json"
    cases = json.loads(test_path.read_text(encoding="utf-8"))

    rows = [
        _eval_mode("patram_alone", cases),
        _eval_mode("patram_plus_rules", cases),
        _eval_mode("full_bidrakshak", cases),
    ]
    df = pd.DataFrame(rows)

    out_dir = ROOT / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "eval_results.csv", index=False)
    (out_dir / "eval_summary.json").write_text(
        json.dumps({"is_synthetic_fixture": True, "dataset": str(test_path), "results": rows}, indent=2),
        encoding="utf-8",
    )

    print("=== BidRakshak AI Evaluation (Synthetic Test Dataset: 10 Held-Out Cases) ===")
    print(df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

