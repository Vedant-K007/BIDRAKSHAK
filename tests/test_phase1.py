"""Phase 1 tests for PDF rendering, Patram config, error handling, and raw persistence."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import torch  # Ensure torch is initialized once before sys.modules patching
from PIL import Image
from pydantic import ValidationError

from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from ingestion.pdf_renderer import PDFRenderError, render_pdf_page
from patram.config import OFFICIAL_PATRAM_MODEL_ID, PatramConfig
from patram.inference import (
    PatramExecutionRecord,
    run_patram_inference,
    save_raw_output_artifact,
)
from patram.loader import (
    LoadedPatramModel,
    PatramAccessError,
    PatramMemoryError,
    load_patram_model,
)


def test_pdf_rendering_and_image_existence(tmp_path: Path) -> None:
    pdf_path = create_synthetic_tender_pdf(tmp_path / "synthetic_tender.pdf")
    rendered = render_pdf_page(
        pdf_path=pdf_path,
        page_number=1,
        output_dir=tmp_path / "page_images",
        dpi=150,
    )
    img_path = Path(rendered.image_path)
    assert img_path.exists()
    assert img_path.stat().st_size > 0
    assert rendered.page_number == 1
    assert rendered.total_pages == 2
    with Image.open(img_path) as img:
        assert img.size == (rendered.width, rendered.height)


def test_pdf_rendering_invalid_page_raises(tmp_path: Path) -> None:
    pdf_path = create_synthetic_tender_pdf(tmp_path / "synthetic_tender.pdf")
    with pytest.raises(PDFRenderError):
        render_pdf_page(pdf_path=pdf_path, page_number=99, output_dir=tmp_path / "page_images")


def test_configuration_validation_and_secret_redaction() -> None:
    cfg = PatramConfig(hf_token="hf_secret_123")
    assert cfg.model_id == OFFICIAL_PATRAM_MODEL_ID
    assert cfg.trust_remote_code is True
    snap = cfg.safe_snapshot()
    assert snap["hf_token_configured"] is True
    assert "hf_secret_123" not in json.dumps(snap)

    with pytest.raises(ValidationError):
        PatramConfig(model_id="openai/gpt-4o")

    with pytest.raises(ValidationError):
        PatramConfig(trust_remote_code=False)


def test_missing_model_access_classification(tmp_path: Path) -> None:
    cfg = PatramConfig(backend="transformers", torch_dtype="float32")
    fake_transformers = SimpleNamespace(
        AutoProcessor=SimpleNamespace(
            from_pretrained=MagicMock(
                side_effect=RuntimeError("401 Client Error: GatedRepoError access denied")
            )
        ),
        AutoModelForImageTextToText=SimpleNamespace(from_pretrained=MagicMock()),
    )
    with patch.dict("sys.modules", {"transformers": fake_transformers}):
        with pytest.raises(PatramAccessError):
            load_patram_model(cfg)

    pdf_path = create_synthetic_tender_pdf(tmp_path / "synthetic_tender.pdf")
    rendered = render_pdf_page(pdf_path, page_number=1, output_dir=tmp_path / "pages")
    with patch(
        "patram.inference.load_patram_model",
        side_effect=PatramAccessError("Gated repo requires HF_TOKEN"),
    ):
        rec = run_patram_inference(
            image_path=Path(rendered.image_path),
            prompt="Extract Tender Reference No.",
            config=cfg,
            artifact_dir=tmp_path / "raw_outputs",
        )
    assert rec.status == "failed"
    assert rec.raw_output is None
    assert rec.error_type == "PatramAccessError"


def test_inference_failure_handling_and_oom(tmp_path: Path) -> None:
    pdf_path = create_synthetic_tender_pdf(tmp_path / "synthetic_tender.pdf")
    rendered = render_pdf_page(pdf_path, page_number=1, output_dir=tmp_path / "pages")

    vllm_cfg = PatramConfig(
        backend="vllm",
        vllm_base_url="http://127.0.0.1:59999/v1",
        timeout_seconds=1,
    )
    rec = run_patram_inference(
        image_path=Path(rendered.image_path),
        prompt="Extract EMD",
        config=vllm_cfg,
        artifact_dir=tmp_path / "raw_outputs",
    )
    assert rec.status == "failed"
    assert rec.raw_output is None
    assert rec.error_type is not None

    tf_cfg = PatramConfig(backend="transformers", torch_dtype="float32")
    with patch(
        "patram.inference.load_patram_model",
        side_effect=PatramMemoryError("CUDA out of memory"),
    ):
        rec_oom = run_patram_inference(
            image_path=Path(rendered.image_path),
            prompt="Extract EMD",
            config=tf_cfg,
            artifact_dir=tmp_path / "raw_outputs",
        )
    assert rec_oom.status == "failed"
    assert rec_oom.error_type == "PatramMemoryError"


def test_raw_output_persistence_unchanged(tmp_path: Path) -> None:
    pdf_path = create_synthetic_tender_pdf(tmp_path / "synthetic_tender.pdf")
    rendered = render_pdf_page(pdf_path, page_number=1, output_dir=tmp_path / "pages")

    raw_text = '  {"tender_ref": "GEM/2026/B/SYNTHETIC/00421"}\n  '
    cfg = PatramConfig(backend="transformers", revision="02bef1fe7f87ee19288aacca852a7314567e3d96")

    fake_input_ids = MagicMock()
    fake_input_ids.shape = (1, 4)
    fake_inputs = MagicMock()
    fake_inputs.__getitem__.side_effect = lambda k: fake_input_ids if k == "input_ids" else None
    fake_inputs.to.return_value = fake_inputs

    fake_processor = MagicMock()
    fake_processor.tokenizer.apply_chat_template.return_value = "<prompt>"
    fake_processor.return_value = fake_inputs
    fake_processor.post_process_image_text_to_text.return_value = [raw_text]

    fake_model = MagicMock()
    fake_model.device = "cpu"
    fake_model.generate.return_value = MagicMock()

    loaded = LoadedPatramModel(
        processor=fake_processor,
        model=fake_model,
        model_id=OFFICIAL_PATRAM_MODEL_ID,
        revision="02bef1fe7f87ee19288aacca852a7314567e3d96",
    )

    out_dir = tmp_path / "raw_outputs"
    record = run_patram_inference(
        image_path=Path(rendered.image_path),
        prompt="Extract Tender Reference No.",
        config=cfg,
        document_name=rendered.document_name,
        page_number=rendered.page_number,
        loaded_model=loaded,
        artifact_dir=out_dir,
    )

    assert record.status == "success"
    assert record.raw_output == raw_text
    saved_files = list(out_dir.glob("*.json"))
    assert len(saved_files) == 1
    persisted = PatramExecutionRecord.model_validate_json(saved_files[0].read_text(encoding="utf-8"))
    assert persisted.raw_output == raw_text
    assert persisted.model_id == OFFICIAL_PATRAM_MODEL_ID
    assert persisted.revision == "02bef1fe7f87ee19288aacca852a7314567e3d96"
    assert persisted.prompt == "Extract Tender Reference No."

    extra_path = save_raw_output_artifact(record, output_dir=out_dir, filename="explicit.json")
    assert extra_path.exists()

