"""Phase 1 unit tests for Patram 1.5 environment diagnostics and inference client."""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import torch  # Ensure torch is initialized once before sys.modules patching
from PIL import Image

from bidrakshak.config import Settings
from bidrakshak.inference import (
    PatramClient,
    PatramInferenceResult,
    PatramUnavailableError,
    check_patram_environment,
)


def _dummy_image() -> Image.Image:
    return Image.new("RGB", (64, 64), color="white")


def test_environment_report_does_not_leak_secret_token() -> None:
    secret_val = "hf_super_secret_token_12345"
    settings = Settings(hf_token=secret_val, patram_vllm_base_url="http://127.0.0.1:59999/v1")
    report = check_patram_environment(settings)
    serialized = json.dumps(report.model_dump())
    assert report.hf_token_configured is True
    assert secret_val not in serialized


def test_no_silent_fallback_when_transformers_unavailable() -> None:
    settings = Settings(patram_backend="transformers")
    client = PatramClient(settings)

    with patch(
        "bidrakshak.inference.patram_client.TransformersPatramBackend._load",
        side_effect=PatramUnavailableError("No GPU / gated token"),
    ):
        with pytest.raises(PatramUnavailableError):
            client.infer_page(
                _dummy_image(),
                "Extract title",
                document_name="tender.pdf",
                page_number=1,
            )


def test_no_silent_fallback_when_vllm_unreachable() -> None:
    settings = Settings(
        patram_backend="vllm",
        patram_vllm_base_url="http://127.0.0.1:59999/v1",
        patram_timeout_seconds=1,
    )
    client = PatramClient(settings)
    with pytest.raises(PatramUnavailableError):
        client.infer_page(
            _dummy_image(),
            "Extract title",
            document_name="tender.pdf",
            page_number=1,
        )


def test_explicit_fixture_dev_mode_is_explicitly_labelled() -> None:
    settings = Settings(patram_backend="fixture_dev")
    client = PatramClient(
        settings,
        fixture_responder=lambda doc, page, prompt, attempt: f"raw:{doc}:p{page}:a{attempt}",
    )
    res = client.infer_page(
        _dummy_image(),
        "Extract EMD",
        document_name="sample_tender.pdf",
        page_number=2,
        attempt_index=1,
    )
    assert isinstance(res, PatramInferenceResult)
    assert res.is_synthetic_fixture is True
    assert res.backend == "fixture_dev"
    assert res.model_id == "SYNTHETIC_FIXTURE_NOT_PATRAM"
    assert res.raw_text == "raw:sample_tender.pdf:p2:a1"
    assert res.document_name == "sample_tender.pdf"
    assert res.page_number == 2


def test_transformers_backend_follows_official_model_card_interface() -> None:
    """Verify exact AutoProcessor + AutoModelForImageTextToText call sequence."""
    settings = Settings(patram_backend="transformers", patram_torch_dtype="float32")
    client = PatramClient(settings)

    fake_input_ids = MagicMock()
    fake_input_ids.shape = (1, 5)
    fake_inputs = MagicMock()
    fake_inputs.__getitem__.side_effect = lambda k: fake_input_ids if k == "input_ids" else None
    fake_inputs.keys.return_value = ["input_ids"]
    fake_inputs.to.return_value = fake_inputs

    fake_processor = MagicMock()
    fake_processor.tokenizer.apply_chat_template.return_value = "<chat_prompt>"
    fake_processor.return_value = fake_inputs
    fake_processor.post_process_image_text_to_text.return_value = ['{"title": "Supply of Laptops"}']

    fake_output_tensor = MagicMock()
    fake_model = MagicMock()
    fake_model.device = "cpu"
    fake_model.eval.return_value = fake_model
    fake_model.generate.return_value = fake_output_tensor

    fake_transformers = SimpleNamespace(
        AutoProcessor=SimpleNamespace(from_pretrained=MagicMock(return_value=fake_processor)),
        AutoModelForImageTextToText=SimpleNamespace(
            from_pretrained=MagicMock(return_value=fake_model)
        ),
    )

    with patch.dict(sys.modules, {"transformers": fake_transformers}):
        res = client.infer_page(
            _dummy_image(),
            "Extract title as JSON",
            document_name="gem_tender.pdf",
            page_number=1,
            attempt_index=2,
        )

    fake_transformers.AutoProcessor.from_pretrained.assert_called_once()
    assert fake_transformers.AutoProcessor.from_pretrained.call_args.kwargs["trust_remote_code"] is True
    fake_transformers.AutoModelForImageTextToText.from_pretrained.assert_called_once()
    assert (
        fake_transformers.AutoModelForImageTextToText.from_pretrained.call_args.kwargs[
            "trust_remote_code"
        ]
        is True
    )
    fake_processor.tokenizer.apply_chat_template.assert_called_once()
    fake_model.generate.assert_called_once()
    assert res.is_synthetic_fixture is False
    assert res.backend == "transformers"
    assert res.model_id == "bharatgenai/Patram1.5-7B"
    assert res.raw_text == '{"title": "Supply of Laptops"}'
    assert res.attempt_index == 2


def test_vllm_backend_sends_openai_compatible_chat_completion() -> None:
    settings = Settings(
        patram_backend="vllm",
        patram_vllm_base_url="http://localhost:8000/v1",
    )
    client = PatramClient(settings)

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": '{"emd": "INR 50,000"}'}}]
    }
    mock_resp.raise_for_status.return_value = None

    with patch("bidrakshak.inference.patram_client.requests.post", return_value=mock_resp) as post_mock:
        res = client.infer_page(
            _dummy_image(),
            "Extract EMD",
            document_name="tender.pdf",
            page_number=3,
        )

    post_mock.assert_called_once()
    call_url = post_mock.call_args.args[0]
    call_payload = post_mock.call_args.kwargs["json"]
    assert call_url == "http://localhost:8000/v1/chat/completions"
    assert call_payload["model"] == "bharatgenai/Patram1.5-7B"
    assert call_payload["messages"][0]["content"][0]["type"] == "image_url"
    assert call_payload["messages"][0]["content"][0]["image_url"]["url"].startswith(
        "data:image/png;base64,"
    )
    assert res.is_synthetic_fixture is False
    assert res.backend == "vllm"
    assert res.raw_text == '{"emd": "INR 50,000"}'

