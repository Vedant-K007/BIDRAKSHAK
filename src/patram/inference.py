"""Patram 1.5 inference execution and reproducible raw artifact persistence."""

from __future__ import annotations

import base64
import io
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import requests
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from patram.config import PatramConfig
from patram.exceptions import (
    PatramInferenceError,
    PatramLoadError,
    PatramUnavailableError,
)
from patram.loader import LoadedPatramModel, load_patram_model


class PatramExecutionRecord(BaseModel):
    """Reproducible record of a single Patram 1.5 page-reading attempt."""

    model_config = ConfigDict(protected_namespaces=())

    model_id: str
    revision: str | None = None
    backend: Literal["transformers", "vllm"]
    config_snapshot: dict[str, Any]
    prompt: str
    image_path: str
    document_name: str
    page_number: int = Field(ge=1)
    raw_output: str | None = None
    status: Literal["success", "failed"]
    error_type: str | None = None
    error_message: str | None = None
    runtime_seconds: float = Field(ge=0.0)
    timestamp_utc: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _encode_png_data_url(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _infer_transformers(
    loaded: LoadedPatramModel,
    image: Image.Image,
    prompt: str,
    config: PatramConfig,
) -> str:
    import torch

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image"},
                {"type": "text", "text": prompt},
            ],
        }
    ]
    text = loaded.processor.tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = loaded.processor(
        text=text,
        images=[image.convert("RGB")],
        return_tensors="pt",
    ).to(loaded.model.device)

    with torch.inference_mode():
        output = loaded.model.generate(
            **inputs,
            max_new_tokens=config.max_new_tokens,
            do_sample=config.do_sample,
        )

    decoded = loaded.processor.post_process_image_text_to_text(
        output[:, inputs["input_ids"].shape[1] :]
    )
    if isinstance(decoded, list):
        return decoded[0] if decoded else ""
    return str(decoded)


def _infer_vllm(
    image: Image.Image,
    prompt: str,
    config: PatramConfig,
) -> str:
    url = f"{config.vllm_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": config.model_id,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": _encode_png_data_url(image)}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "max_tokens": config.max_new_tokens,
        "temperature": 0.0,
    }
    resp = requests.post(url, json=payload, timeout=config.timeout_seconds)
    resp.raise_for_status()
    body = resp.json()
    return body["choices"][0]["message"]["content"]


def save_raw_output_artifact(
    record: PatramExecutionRecord,
    output_dir: Path = Path("artifacts/raw_outputs"),
    filename: str | None = None,
) -> Path:
    """Persist a PatramExecutionRecord as JSON without modifying raw_output."""
    output_dir.mkdir(parents=True, exist_ok=True)
    if filename is None:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        stem = Path(record.document_name).stem
        filename = f"{stem}_p{record.page_number}_{record.backend}_{ts}.json"
    out_path = output_dir / filename
    out_path.write_text(record.model_dump_json(indent=2), encoding="utf-8")
    return out_path


def run_patram_inference(
    image_path: Path,
    prompt: str,
    config: PatramConfig,
    *,
    document_name: str | None = None,
    page_number: int = 1,
    loaded_model: LoadedPatramModel | None = None,
    artifact_dir: Path | None = Path("artifacts/raw_outputs"),
) -> PatramExecutionRecord:
    """Run Patram 1.5 on a saved page image and capture raw output or honest failure."""
    t0 = time.perf_counter()
    doc_name = document_name or image_path.name
    revision = loaded_model.revision if loaded_model else config.revision

    try:
        if not image_path.exists():
            raise FileNotFoundError(f"Page image does not exist: {image_path}")
        with Image.open(image_path) as img:
            rgb_image = img.convert("RGB")

        if config.backend == "transformers":
            model_handle = loaded_model or load_patram_model(config)
            revision = model_handle.revision or revision
            raw_output = _infer_transformers(model_handle, rgb_image, prompt, config)
        elif config.backend == "vllm":
            raw_output = _infer_vllm(rgb_image, prompt, config)
        else:
            raise PatramInferenceError(f"Unsupported backend: {config.backend}")

        record = PatramExecutionRecord(
            model_id=config.model_id,
            revision=revision,
            backend=config.backend,
            config_snapshot=config.safe_snapshot(),
            prompt=prompt,
            image_path=str(image_path),
            document_name=doc_name,
            page_number=page_number,
            raw_output=raw_output,
            status="success",
            runtime_seconds=round(time.perf_counter() - t0, 4),
            timestamp_utc=_utc_now_iso(),
        )
    except (PatramLoadError, PatramInferenceError, FileNotFoundError, requests.RequestException) as exc:
        record = PatramExecutionRecord(
            model_id=config.model_id,
            revision=revision,
            backend=config.backend,
            config_snapshot=config.safe_snapshot(),
            prompt=prompt,
            image_path=str(image_path),
            document_name=doc_name,
            page_number=page_number,
            raw_output=None,
            status="failed",
            error_type=type(exc).__name__,
            error_message=str(exc),
            runtime_seconds=round(time.perf_counter() - t0, 4),
            timestamp_utc=_utc_now_iso(),
        )
    except Exception as exc:
        record = PatramExecutionRecord(
            model_id=config.model_id,
            revision=revision,
            backend=config.backend,
            config_snapshot=config.safe_snapshot(),
            prompt=prompt,
            image_path=str(image_path),
            document_name=doc_name,
            page_number=page_number,
            raw_output=None,
            status="failed",
            error_type=type(exc).__name__,
            error_message=str(exc),
            runtime_seconds=round(time.perf_counter() - t0, 4),
            timestamp_utc=_utc_now_iso(),
        )

    if artifact_dir is not None:
        save_raw_output_artifact(record, output_dir=artifact_dir)

    return record

