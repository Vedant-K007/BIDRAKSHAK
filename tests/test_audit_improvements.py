"""Regression tests for Phase 9 differentiation audit improvements."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from extraction.tender_extractor import TenderExtractionPipeline
from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from patram.config import PatramConfig
from patram.inference import PatramExecutionRecord
from pipeline.orchestrator import run_full_analysis
from reliability.decision_engine import build_independent_attempt_prompts


def test_pipeline_supports_custom_independent_prompt_builder(tmp_path: Path) -> None:
    pdf = create_synthetic_tender_pdf(tmp_path / "tender.pdf")
    seen_prompts: list[str] = []

    def _runner(img: Path, prompt: str, doc: str, page: int) -> PatramExecutionRecord:
        seen_prompts.append(prompt)
        return PatramExecutionRecord(
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            backend="transformers",
            config_snapshot={},
            prompt=prompt,
            image_path=str(img),
            document_name=doc,
            page_number=page,
            raw_output="{}",
            status="success",
            runtime_seconds=0.01,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
        )

    p1 = TenderExtractionPipeline(
        PatramConfig(),
        page_images_dir=tmp_path / "imgs",
        raw_outputs_dir=tmp_path / "raw",
        page_runner=_runner,
        prompt_builder=lambda d, p: build_independent_attempt_prompts(d, p)[0],
    )
    p2 = TenderExtractionPipeline(
        PatramConfig(),
        page_images_dir=tmp_path / "imgs",
        raw_outputs_dir=tmp_path / "raw",
        page_runner=_runner,
        prompt_builder=lambda d, p: build_independent_attempt_prompts(d, p)[1],
    )
    p1.extract_from_pdfs([pdf])
    p2.extract_from_pdfs([pdf])

    assert any("[Attempt 1" in pr for pr in seen_prompts)
    assert any("[Attempt 2" in pr for pr in seen_prompts)


def test_run_full_analysis_uses_distinct_prompts_and_reads_supporting_pdfs(tmp_path: Path) -> None:
    tender_pdf = create_synthetic_tender_pdf(tmp_path / "tender.pdf")
    sup_pdf = create_synthetic_tender_pdf(tmp_path / "udyam_support.pdf")
    prompts_called: list[tuple[str, str]] = []

    def _fake_infer(
        *,
        image_path: Path,
        prompt: str,
        config: PatramConfig,
        document_name: str,
        page_number: int,
        **kwargs: object,
    ) -> PatramExecutionRecord:
        prompts_called.append((document_name, prompt))
        if document_name == "udyam_support.pdf":
            raw = "Valid Udyam Registration Certificate - Micro Enterprise"
        else:
            raw = json.dumps(
                {
                    "identity": {
                        "tender_title": {
                            "value": "Workstations",
                            "source_text": "Supply of Workstations",
                            "extraction_status": "EXTRACTED",
                        }
                    },
                    "financial": {
                        "emd_amount": {
                            "value": "INR 2,50,000",
                            "source_text": "EMD Amount: INR 2,50,000",
                            "extraction_status": "EXTRACTED",
                        },
                        "emd_exemption_conditions": {
                            "value": "Exempted for valid MSE / Udyam Registered Bidders",
                            "source_text": "Exempted for valid MSE / Udyam Registered Bidders",
                            "extraction_status": "EXTRACTED",
                        },
                    },
                }
            )
        return PatramExecutionRecord(
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            backend="transformers",
            config_snapshot={},
            prompt=prompt,
            image_path=str(image_path),
            document_name=document_name,
            page_number=page_number,
            raw_output=raw,
            status="success",
            runtime_seconds=0.01,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
        )

    with patch("extraction.tender_extractor.run_patram_inference", side_effect=_fake_infer), patch(
        "pipeline.orchestrator.run_patram_inference", side_effect=_fake_infer
    ):
        bundle = run_full_analysis(
            tender_pdfs=[tender_pdf],
            supporting_pdfs=[sup_pdf],
            config=PatramConfig(),
            data_dir=tmp_path / "data",
        )

    tender_prompts = [pr for doc, pr in prompts_called if doc == "tender.pdf"]
    assert any("[Attempt 1" in pr for pr in tender_prompts)
    assert any("[Attempt 2" in pr for pr in tender_prompts)
    assert any(doc == "udyam_support.pdf" for doc, _ in prompts_called)
    assert bundle.emd_result is not None
    assert bundle.emd_result.decision == "ACCEPT"
    assert bundle.emd_result.supporting_document == "udyam_support.pdf"

