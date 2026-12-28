"""Phase 8 end-to-end tests for pipeline orchestrator, upload validation, and reports."""

from __future__ import annotations

from pathlib import Path

from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from pipeline.orchestrator import (
    AnalysisRunStore,
    load_synthetic_demo_bundle,
    validate_uploaded_pdf,
)
from pipeline.report_generator import generate_json_report, generate_markdown_report


def test_validate_uploaded_pdf(tmp_path: Path) -> None:
    pdf_path = create_synthetic_tender_pdf(tmp_path / "valid.pdf")
    valid_bytes = pdf_path.read_bytes()

    ok, _ = validate_uploaded_pdf("valid.pdf", valid_bytes)
    assert ok is True

    ok_ext, _ = validate_uploaded_pdf("notes.txt", valid_bytes)
    assert ok_ext is False

    ok_empty, _ = validate_uploaded_pdf("empty.pdf", b"")
    assert ok_empty is False

    ok_corrupt, _ = validate_uploaded_pdf("corrupt.pdf", b"%PDF-1.4 broken bytes")
    assert ok_corrupt is False


def test_synthetic_demo_bundle_and_report_generation(tmp_path: Path) -> None:
    bundle = load_synthetic_demo_bundle(data_dir=tmp_path)
    assert bundle.is_synthetic_fixture is True
    assert bundle.patram_backend_used == "SYNTHETIC_FIXTURE_NOT_PATRAM"
    assert len(bundle.page_images_by_doc["synthetic_tender_sample.pdf"]) == 2
    for img_path in bundle.page_images_by_doc["synthetic_tender_sample.pdf"]:
        assert Path(img_path).exists()

    store = AnalysisRunStore(tmp_path / "bidrakshak.db")
    recent = store.list_recent()
    assert any(r["run_id"] == bundle.run_id for r in recent)
    reloaded = store.load(bundle.run_id)
    assert reloaded is not None
    assert reloaded.run_id == bundle.run_id

    md = generate_markdown_report(bundle)
    assert "BidRakshak AI — Tender Readiness Report" in md
    assert "GEM/2026/B/SYNTHETIC/00421" in md
    assert "Knockout-First Key Risks" in md

    js = generate_json_report(bundle)
    assert bundle.run_id in js

