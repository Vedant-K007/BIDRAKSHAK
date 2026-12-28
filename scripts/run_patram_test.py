"""Phase 1 end-to-end Patram 1.5 test on a rendered synthetic tender page."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from ingestion.pdf_renderer import render_pdf_page
from patram.config import load_patram_config
from patram.inference import run_patram_inference

DEFAULT_PROMPT = (
    "Read this tender document page image and extract the Tender Reference No., "
    "Procuring Department, Bid Submission Deadline, EMD Amount, and Minimum Turnover."
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Phase 1 Patram 1.5 test.")
    parser.add_argument(
        "--backend",
        choices=["transformers", "vllm"],
        default=None,
        help="Patram execution backend (defaults to PATRAM_BACKEND or 'transformers').",
    )
    parser.add_argument("--page", type=int, default=1, help="1-indexed PDF page to render.")
    parser.add_argument("--dpi", type=int, default=200, help="Rendering DPI.")
    args = parser.parse_args()

    pdf_path = ROOT / "fixtures" / "synthetic_tender_sample.pdf"
    if not pdf_path.exists():
        create_synthetic_tender_pdf(pdf_path)

    rendered = render_pdf_page(
        pdf_path=pdf_path,
        page_number=args.page,
        output_dir=ROOT / "artifacts" / "page_images",
        dpi=args.dpi,
    )
    print("=== Rendered Page ===")
    print(json.dumps(rendered.model_dump(), indent=2))

    cfg = load_patram_config(backend=args.backend)
    record = run_patram_inference(
        image_path=Path(rendered.image_path),
        prompt=DEFAULT_PROMPT,
        config=cfg,
        document_name=rendered.document_name,
        page_number=rendered.page_number,
        artifact_dir=ROOT / "artifacts" / "raw_outputs",
    )

    print("=== Patram 1.5 Execution Record ===")
    print(json.dumps(record.model_dump(), indent=2))
    return 0 if record.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())

