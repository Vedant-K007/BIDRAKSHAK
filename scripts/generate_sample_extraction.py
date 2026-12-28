"""Generate a clearly labelled synthetic sample structured output for Phase 2."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from extraction.tender_extractor import TenderExtractionPipeline
from extraction.validators import validate_tender_extraction
from fixtures.generate_synthetic_tender import create_synthetic_tender_pdf
from patram.config import OFFICIAL_PATRAM_MODEL_ID, PatramConfig
from patram.inference import PatramExecutionRecord

_PAGE_1_SYNTHETIC_JSON = json.dumps(
    {
        "identity": {
            "tender_title": {
                "value": "Supply & Installation of 50 Desktop Workstations",
                "source_text": "Tender Title: Supply & Installation of 50 Desktop Workstations",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "tender_reference_number": {
                "value": "GEM/2026/B/SYNTHETIC/00421",
                "source_text": "Tender Ref No.: GEM/2026/B/SYNTHETIC/00421",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "department": {
                "value": "Directorate of Technical Education (Synthetic Demo)",
                "source_text": "Procuring Department: Directorate of Technical Education (Synthetic Demo)",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "issuing_authority": {"value": None, "source_text": None, "extraction_status": "MISSING"},
            "estimated_contract_value": {"value": None, "source_text": None, "extraction_status": "MISSING"},
        },
        "timeline": {
            "publication_date": {"value": None, "source_text": None, "extraction_status": "MISSING"},
            "pre_bid_meeting_date": {"value": None, "source_text": None, "extraction_status": "MISSING"},
            "clarification_deadline": {
                "value": "05-01-2027 at 17:00 HRS IST",
                "source_text": "Pre-Bid Query Deadline: 05-01-2027 at 17:00 HRS IST",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "submission_deadline": {
                "value": "15-01-2027 at 15:00 HRS IST",
                "source_text": "Bid Submission Deadline: 15-01-2027 at 15:00 HRS IST",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "opening_date": {"value": None, "source_text": None, "extraction_status": "MISSING"},
        },
        "financial": {
            "emd_amount": {
                "value": "INR 2,50,000",
                "source_text": "EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam Registered Bidders)",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "emd_exemption_conditions": {
                "value": "Exempted for valid MSE / Udyam Registered Bidders",
                "source_text": "EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam Registered Bidders)",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "minimum_annual_turnover": {
                "value": "INR 1.50 Crore",
                "source_text": "Minimum Average Annual Turnover: INR 1.50 Crore over last 3 financial years",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "net_worth_requirements": {"value": None, "source_text": None, "extraction_status": "MISSING"},
            "financial_year_period": {
                "value": "FY 2023-24, 2024-25, 2025-26",
                "source_text": "CA-certified Annual Turnover Certificate (FY 2023-24, 2024-25, 2025-26)",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
        },
        "technical": {
            "similar_work_definition": {
                "value": "IT hardware supply orders",
                "source_text": "Similar Work Experience: At least 2 completed IT hardware supply orders",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "minimum_project_count": {
                "value": 2,
                "source_text": "At least 2 completed IT hardware supply orders",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "minimum_project_value": {
                "value": "INR 40,00,000",
                "source_text": "each of value >= INR 40,00,000 in the last 5 years.",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
            "required_completion_period": {"value": None, "source_text": None, "extraction_status": "MISSING"},
            "experience_date_window": {
                "value": "last 5 years",
                "source_text": "each of value >= INR 40,00,000 in the last 5 years.",
                "extraction_status": "EXTRACTED",
                "evidence_type": "EXPLICIT",
            },
        },
        "mandatory_documents": {
            "certificates": [
                {
                    "value": "Work Completion Certificates with Order Value and Completion Date",
                    "source_text": "Work Completion Certificates with Order Value and Completion Date",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
            "registrations": [
                {
                    "value": "Valid Udyam Registration Certificate",
                    "source_text": "Valid Udyam Registration Certificate (for MSME EMD exemption)",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
            "declarations": [
                {
                    "value": "Signed Non-Blacklisting Self-Declaration",
                    "source_text": "Signed Non-Blacklisting Self-Declaration",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
            "financial_statements": [
                {
                    "value": "CA-certified Annual Turnover Certificate (FY 2023-24, 2024-25, 2025-26)",
                    "source_text": "CA-certified Annual Turnover Certificate (FY 2023-24, 2024-25, 2025-26)",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
            "technical_documents": [],
            "other_required_attachments": [],
        },
        "additional_conditions": {
            "disqualification_clauses": [],
            "special_eligibility_restrictions": [],
            "required_formats": [],
            "other_mandatory_conditions": [],
        },
    }
)

_PAGE_2_SYNTHETIC_JSON = json.dumps(
    {
        "identity": {},
        "timeline": {},
        "financial": {},
        "technical": {},
        "mandatory_documents": {},
        "additional_conditions": {
            "disqualification_clauses": [
                {
                    "value": "Conditional bids or incomplete experience proofs are liable for rejection.",
                    "source_text": "Conditional bids or incomplete experience proofs are liable for rejection.",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
            "special_eligibility_restrictions": [],
            "required_formats": [],
            "other_mandatory_conditions": [
                {
                    "value": "All uploaded certificates must be clearly legible and signed by authorized signatory.",
                    "source_text": "All uploaded certificates must be clearly legible and signed by authorized signatory.",
                    "extraction_status": "EXTRACTED",
                    "evidence_type": "EXPLICIT",
                }
            ],
        },
    }
)


def generate_sample_structured_output() -> Path:
    """Run TenderExtractionPipeline on synthetic PDF with synthetic fixture responses."""
    pdf_path = ROOT / "fixtures" / "synthetic_tender_sample.pdf"
    if not pdf_path.exists():
        create_synthetic_tender_pdf(pdf_path)

    cfg = PatramConfig(backend="transformers")

    def _synthetic_runner(image_path: Path, prompt: str, doc_name: str, page_num: int) -> PatramExecutionRecord:
        raw = _PAGE_1_SYNTHETIC_JSON if page_num == 1 else _PAGE_2_SYNTHETIC_JSON
        return PatramExecutionRecord(
            model_id="SYNTHETIC_FIXTURE_NOT_PATRAM",
            revision=None,
            backend="transformers",
            config_snapshot=cfg.safe_snapshot(),
            prompt=prompt,
            image_path=str(image_path),
            document_name=doc_name,
            page_number=page_num,
            raw_output=raw,
            status="success",
            runtime_seconds=0.0,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
        )

    pipeline = TenderExtractionPipeline(
        cfg,
        page_images_dir=ROOT / "artifacts" / "page_images",
        raw_outputs_dir=ROOT / "artifacts" / "raw_outputs",
        page_runner=_synthetic_runner,
        is_synthetic_fixture=True,
    )
    result = pipeline.extract_from_pdfs([pdf_path])
    errors = validate_tender_extraction(result)
    assert not errors, f"Validation errors: {errors}"

    out_path = ROOT / "artifacts" / "sample_structured_extraction.json"
    out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return out_path


if __name__ == "__main__":
    p = generate_sample_structured_output()
    print(f"Generated validated synthetic sample output: {p}")

