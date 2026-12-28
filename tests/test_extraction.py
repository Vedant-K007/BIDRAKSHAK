"""Phase 2 tests for Tender Intelligence Engine schemas, normalizers, and pipeline."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from extraction.normalizers import normalize_indian_currency, normalize_tender_date
from extraction.schemas import ExtractedField, StructuredTenderExtraction
from extraction.tender_extractor import TenderExtractionPipeline
from extraction.validators import validate_tender_extraction
from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from patram.config import PatramConfig
from patram.inference import PatramExecutionRecord


def test_extracted_field_requires_evidence_and_keeps_missing_null() -> None:
    with pytest.raises(ValidationError):
        ExtractedField(
            value="INR 50,000",
            extraction_status="EXTRACTED",
            source_document="tender.pdf",
            page_number=1,
            source_text=None,
        )

    with pytest.raises(ValidationError):
        ExtractedField(value="unexpected", extraction_status="MISSING")

    missing = ExtractedField.missing()
    assert missing.value is None
    assert missing.extraction_status == "MISSING"


def test_currency_normalization_preserves_original_text() -> None:
    c1 = normalize_indian_currency("INR 2,50,000")
    assert c1.raw_text == "INR 2,50,000"
    assert c1.amount_inr == 250000.0

    c2 = normalize_indian_currency("INR 1.50 Crore")
    assert c2.raw_text == "INR 1.50 Crore"
    assert c2.amount_inr == 15000000.0

    c3 = normalize_indian_currency("Rs. 25 Lakh")
    assert c3.raw_text == "Rs. 25 Lakh"
    assert c3.amount_inr == 2500000.0

    ambiguous = normalize_indian_currency("As per GeM terms")
    assert ambiguous.raw_text == "As per GeM terms"
    assert ambiguous.amount_inr is None


def test_date_normalization_preserves_original_text() -> None:
    d1 = normalize_tender_date("15-01-2027 at 15:00 HRS IST")
    assert d1.raw_text == "15-01-2027 at 15:00 HRS IST"
    assert d1.iso_date == "2027-01-15"
    assert d1.iso_datetime == "2027-01-15T15:00:00"

    d2 = normalize_tender_date("5 January 2027")
    assert d2.raw_text == "5 January 2027"
    assert d2.iso_date == "2027-01-05"

    unclear = normalize_tender_date("To be notified later")
    assert unclear.raw_text == "To be notified later"
    assert unclear.iso_date is None


def test_multi_page_extraction_conflict_and_failed_page_tracking(tmp_path: Path) -> None:
    pdf1 = create_synthetic_tender_pdf(tmp_path / "tender_main.pdf")
    pdf2 = create_synthetic_tender_pdf(tmp_path / "tender_addendum.pdf")
    cfg = PatramConfig(backend="transformers")

    def _runner(image_path: Path, prompt: str, doc_name: str, page_num: int) -> PatramExecutionRecord:
        if doc_name == "tender_main.pdf" and page_num == 1:
            raw = json.dumps(
                {
                    "identity": {
                        "tender_reference_number": {
                            "value": "GEM/2026/B/001",
                            "source_text": "Ref: GEM/2026/B/001",
                            "extraction_status": "EXTRACTED",
                        }
                    },
                    "financial": {
                        "emd_amount": {
                            "value": "INR 2,50,000",
                            "source_text": "EMD Amount: INR 2,50,000",
                            "extraction_status": "EXTRACTED",
                        }
                    },
                }
            )
            return PatramExecutionRecord(
                model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
                backend="transformers",
                config_snapshot=cfg.safe_snapshot(),
                prompt=prompt,
                image_path=str(image_path),
                document_name=doc_name,
                page_number=page_num,
                raw_output=raw,
                status="success",
                runtime_seconds=0.01,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
            )
        if doc_name == "tender_main.pdf" and page_num == 2:
            return PatramExecutionRecord(
                model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
                backend="transformers",
                config_snapshot=cfg.safe_snapshot(),
                prompt=prompt,
                image_path=str(image_path),
                document_name=doc_name,
                page_number=page_num,
                raw_output=None,
                status="failed",
                error_type="PatramInferenceError",
                error_message="Simulated page read failure",
                runtime_seconds=0.01,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
            )
        if doc_name == "tender_addendum.pdf" and page_num == 1:
            raw = json.dumps(
                {
                    "financial": {
                        "emd_amount": {
                            "value": "INR 3,00,000",
                            "source_text": "Revised EMD Amount: INR 3,00,000",
                            "extraction_status": "EXTRACTED",
                        }
                    }
                }
            )
            return PatramExecutionRecord(
                model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
                backend="transformers",
                config_snapshot=cfg.safe_snapshot(),
                prompt=prompt,
                image_path=str(image_path),
                document_name=doc_name,
                page_number=page_num,
                raw_output=raw,
                status="success",
                runtime_seconds=0.01,
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
            )
        return PatramExecutionRecord(
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            backend="transformers",
            config_snapshot=cfg.safe_snapshot(),
            prompt=prompt,
            image_path=str(image_path),
            document_name=doc_name,
            page_number=page_num,
            raw_output="{}",
            status="success",
            runtime_seconds=0.01,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
        )

    pipeline = TenderExtractionPipeline(
        cfg,
        page_images_dir=tmp_path / "page_images",
        raw_outputs_dir=tmp_path / "raw_outputs",
        page_runner=_runner,
        is_synthetic_fixture=True,
    )
    result = pipeline.extract_from_pdfs([pdf1, pdf2])

    assert len(result.documents_processed) == 2
    assert len(result.page_statuses) == 4
    failed_pages = [p for p in result.page_statuses if p.status == "failed"]
    assert len(failed_pages) == 1
    assert failed_pages[0].document_name == "tender_main.pdf"
    assert failed_pages[0].page_number == 2

    assert result.identity.tender_reference_number.value == "GEM/2026/B/001"
    assert result.identity.tender_reference_number.page_number == 1
    assert result.identity.issuing_authority.extraction_status == "MISSING"
    assert result.identity.issuing_authority.value is None

    # Conflicting EMD across two documents is flagged AMBIGUOUS rather than silently overwritten
    assert result.financial.emd_amount.extraction_status == "AMBIGUOUS"
    assert result.financial.emd_amount.value is None
    assert not validate_tender_extraction(result)


def test_sample_structured_extraction_artifact_validates() -> None:
    sample_path = Path("artifacts/sample_structured_extraction.json")
    assert sample_path.exists(), "Run scripts/generate_sample_extraction.py first."
    parsed = StructuredTenderExtraction.model_validate_json(sample_path.read_text(encoding="utf-8"))
    assert parsed.is_synthetic_fixture is True
    assert parsed.financial.emd_amount.value == "INR 2,50,000"
    assert parsed.financial.emd_amount.normalized_currency is not None
    assert parsed.financial.emd_amount.normalized_currency.amount_inr == 250000.0
    assert parsed.timeline.submission_deadline.value == "15-01-2027 at 15:00 HRS IST"
    assert parsed.timeline.submission_deadline.normalized_date is not None
    assert parsed.timeline.submission_deadline.normalized_date.iso_date == "2027-01-15"
    assert parsed.identity.issuing_authority.extraction_status == "MISSING"
    assert parsed.identity.issuing_authority.value is None
    assert not validate_tender_extraction(parsed)

