"""Patram 1.5 (bharatgenai/Patram1.5-7B) inference client and backends.

Follows the official Hugging Face model card interfaces:
1. Local Transformers: AutoProcessor + AutoModelForImageTextToText (trust_remote_code=True),
   processor.tokenizer.apply_chat_template(..., tokenize=False, add_generation_prompt=True),
   processor(text=text, images=[image], return_tensors="pt"),
   model.generate(**inputs, max_new_tokens=..., do_sample=False),
   processor.post_process_image_text_to_text(...).
2. vLLM OpenAI-compatible server: POST /v1/chat/completions with base64 page image.
3. Explicit fixture development mode: ONLY when explicitly requested via backend='fixture_dev'
   (never used as a silent fallback).
"""

from __future__ import annotations

import base64
import hashlib
import io
import time
from datetime import datetime, timezone
from typing import Any, Callable, Literal, Protocol

import requests
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from bidrakshak.config import Settings


class PatramUnavailableError(RuntimeError):
    """Raised when Patram 1.5 cannot execute on the configured backend."""


class PatramInferenceResult(BaseModel):
    """Raw, unmodified Patram 1.5 inference output with provenance metadata."""

    model_config = ConfigDict(protected_namespaces=())

    raw_text: str
    model_id: str
    backend: Literal["transformers", "vllm", "fixture_dev"]
    is_synthetic_fixture: bool = False
    document_name: str
    page_number: int = Field(ge=1)
    attempt_index: int = Field(default=1, ge=1)
    prompt_sha256: str
    latency_ms: float = Field(ge=0.0)
    timestamp_utc: str


class PatramBackend(Protocol):
    """Protocol implemented by all Patram inference backends."""

    def infer_page(
        self,
        image: Image.Image,
        prompt: str,
        *,
        document_name: str,
        page_number: int,
        attempt_index: int = 1,
    ) -> PatramInferenceResult:
        """Run inference on a single rendered page image."""


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _encode_image_data_url(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


class TransformersPatramBackend:
    """Official Hugging Face Transformers inference for bharatgenai/Patram1.5-7B."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self._processor: Any = None
        self._model: Any = None

    def _load(self) -> None:
        if self._processor is not None and self._model is not None:
            return

        try:
            import torch
            from transformers import AutoModelForImageTextToText, AutoProcessor
        except ImportError as exc:
            raise PatramUnavailableError(
                f"Required libraries for Patram Transformers backend are missing: {exc}"
            ) from exc

        dtype_map = {
            "bfloat16": torch.bfloat16,
            "float16": torch.float16,
            "float32": torch.float32,
        }
        torch_dtype = dtype_map[self.settings.patram_torch_dtype]
        token = (
            self.settings.hf_token.get_secret_value()
            if self.settings.has_hf_token()
            else None
        )

        try:
            self._processor = AutoProcessor.from_pretrained(
                self.settings.patram_model_id,
                trust_remote_code=True,
                token=token,
            )
            self._model = AutoModelForImageTextToText.from_pretrained(
                self.settings.patram_model_id,
                trust_remote_code=True,
                torch_dtype=torch_dtype,
                device_map=self.settings.patram_device_map,
                token=token,
            ).eval()
        except Exception as exc:
            raise PatramUnavailableError(
                f"Failed to load {self.settings.patram_model_id} via Transformers: {exc}. "
                "Verify HF_TOKEN access to the gated repo, CUDA availability, and GPU VRAM."
            ) from exc

    def infer_page(
        self,
        image: Image.Image,
        prompt: str,
        *,
        document_name: str,
        page_number: int,
        attempt_index: int = 1,
    ) -> PatramInferenceResult:
        """Run documented AutoProcessor + AutoModelForImageTextToText inference."""
        self._load()
        import torch

        t0 = time.perf_counter()
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image"},
                    {"type": "text", "text": prompt},
                ],
            }
        ]

        text = self._processor.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self._processor(
            text=text,
            images=[image.convert("RGB")],
            return_tensors="pt",
        ).to(self._model.device)

        with torch.inference_mode():
            output = self._model.generate(
                **inputs,
                max_new_tokens=self.settings.patram_max_new_tokens,
                do_sample=False,
            )

        decoded = self._processor.post_process_image_text_to_text(
            output[:, inputs["input_ids"].shape[1] :]
        )
        raw_text = decoded[0] if isinstance(decoded, list) and decoded else str(decoded)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return PatramInferenceResult(
            raw_text=raw_text,
            model_id=self.settings.patram_model_id,
            backend="transformers",
            is_synthetic_fixture=False,
            document_name=document_name,
            page_number=page_number,
            attempt_index=attempt_index,
            prompt_sha256=_sha256(prompt),
            latency_ms=latency_ms,
            timestamp_utc=_utc_now_iso(),
        )


class VLLMPatramBackend:
    """Official vLLM OpenAI-compatible inference for bharatgenai/Patram1.5-7B."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()

    def infer_page(
        self,
        image: Image.Image,
        prompt: str,
        *,
        document_name: str,
        page_number: int,
        attempt_index: int = 1,
    ) -> PatramInferenceResult:
        """Send rendered page image and prompt to `vllm serve bharatgenai/Patram1.5-7B`."""
        t0 = time.perf_counter()
        url = f"{self.settings.patram_vllm_base_url.rstrip('/')}/chat/completions"
        data_url = _encode_image_data_url(image)

        payload = {
            "model": self.settings.patram_model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": prompt},
                    ],
                }
            ],
            "max_tokens": self.settings.patram_max_new_tokens,
            "temperature": 0.0,
        }

        try:
            resp = requests.post(
                url,
                json=payload,
                timeout=self.settings.patram_timeout_seconds,
            )
            resp.raise_for_status()
            body = resp.json()
            raw_text = body["choices"][0]["message"]["content"]
        except Exception as exc:
            raise PatramUnavailableError(
                f"Failed to query Patram vLLM endpoint at {url}: {exc}"
            ) from exc

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return PatramInferenceResult(
            raw_text=raw_text,
            model_id=self.settings.patram_model_id,
            backend="vllm",
            is_synthetic_fixture=False,
            document_name=document_name,
            page_number=page_number,
            attempt_index=attempt_index,
            prompt_sha256=_sha256(prompt),
            latency_ms=latency_ms,
            timestamp_utc=_utc_now_iso(),
        )


FixtureResponder = Callable[[str, int, str, int], str]


class ExplicitFixtureDevBackend:
    """Explicitly-labelled synthetic fixture backend for development and testing.

    NEVER used as a silent fallback. Every output is marked is_synthetic_fixture=True.
    """

    def __init__(self, responder: FixtureResponder | None = None) -> None:
        self._responder = responder

    def infer_page(
        self,
        image: Image.Image,
        prompt: str,
        *,
        document_name: str,
        page_number: int,
        attempt_index: int = 1,
    ) -> PatramInferenceResult:
        """Return an explicitly labelled synthetic fixture response."""
        t0 = time.perf_counter()
        _ = image.size  # Ensure a valid PIL image was provided
        if self._responder is not None:
            raw_text = self._responder(document_name, page_number, prompt, attempt_index)
        else:
            raw_text = (
                f"[SYNTHETIC_FIXTURE_DEV_MODE] document={document_name} page={page_number} "
                f"attempt={attempt_index}"
            )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return PatramInferenceResult(
            raw_text=raw_text,
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            backend="fixture_dev",
            is_synthetic_fixture=True,
            document_name=document_name,
            page_number=page_number,
            attempt_index=attempt_index,
            prompt_sha256=_sha256(prompt),
            latency_ms=latency_ms,
            timestamp_utc=_utc_now_iso(),
        )


class PatramClient:
    """Unified Patram 1.5 client with strict backend selection (no silent fallback)."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        fixture_responder: FixtureResponder | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self.backend_name = self.settings.patram_backend
        if self.backend_name == "transformers":
            self._backend: PatramBackend = TransformersPatramBackend(self.settings)
        elif self.backend_name == "vllm":
            self._backend = VLLMPatramBackend(self.settings)
        elif self.backend_name == "fixture_dev":
            self._backend = ExplicitFixtureDevBackend(responder=fixture_responder)
        else:
            raise ValueError(f"Unsupported PATRAM_BACKEND: {self.backend_name}")

    def infer_page(
        self,
        image: Image.Image,
        prompt: str,
        *,
        document_name: str,
        page_number: int,
        attempt_index: int = 1,
    ) -> PatramInferenceResult:
        """Run inference on a single page image using the configured backend."""
        return self._backend.infer_page(
            image,
            prompt,
            document_name=document_name,
            page_number=page_number,
            attempt_index=attempt_index,
        )

