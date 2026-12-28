"""CLI script to verify Patram 1.5 environment and inference interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bidrakshak.config import Settings
from bidrakshak.inference import PatramClient, PatramUnavailableError, check_patram_environment


def _make_sample_page() -> Image.Image:
    img = Image.new("RGB", (800, 300), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((24, 30), "GOVERNMENT TENDER NOTICE - SYNTHETIC TEST PAGE", fill="black")
    draw.text((24, 70), "Tender Ref: GEM/2026/B/0001234", fill="black")
    draw.text((24, 110), "EMD Amount: INR 2,50,000 (MSME Exemption Applicable)", fill="black")
    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Patram 1.5 environment and inference.")
    parser.add_argument(
        "--backend",
        choices=["transformers", "vllm", "fixture_dev"],
        default=None,
        help="Override PATRAM_BACKEND from environment.",
    )
    parser.add_argument(
        "--run-inference",
        action="store_true",
        help="Attempt a single-page inference call after environment diagnostics.",
    )
    args = parser.parse_args()

    settings = Settings()
    if args.backend is not None:
        settings = settings.model_copy(update={"patram_backend": args.backend})

    report = check_patram_environment(settings)
    print("=== Patram 1.5 Environment Report ===")
    print(json.dumps(report.model_dump(), indent=2))

    if not args.run_inference:
        return 0

    client = PatramClient(settings)
    sample_img = _make_sample_page()
    try:
        result = client.infer_page(
            sample_img,
            "Extract the Tender Ref and EMD Amount from this document image.",
            document_name="synthetic_smoke_page.png",
            page_number=1,
        )
        print("=== Inference Result ===")
        print(json.dumps(result.model_dump(), indent=2))
        return 0
    except PatramUnavailableError as exc:
        print(f"[BLOCKED] Patram 1.5 cannot run on backend '{settings.patram_backend}': {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

