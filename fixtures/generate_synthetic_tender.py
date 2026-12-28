"""Generate a synthetic Indian MSME tender PDF fixture for Phase 1 testing."""

from __future__ import annotations

from pathlib import Path

import fitz


def create_synthetic_tender_pdf(output_path: Path = Path("fixtures/synthetic_tender_sample.pdf")) -> Path:
    """Create a 2-page synthetic tender PDF using PyMuPDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()

    page1 = doc.new_page(width=595, height=842)
    lines_p1 = [
        (50, 60, 14, "GOVERNMENT PROCUREMENT PORTAL - SYNTHETIC TENDER NOTICE (TEST FIXTURE)"),
        (50, 90, 11, "Tender Reference No.: GEM/2026/B/SYNTHETIC/00421"),
        (50, 112, 11, "Procuring Department: Directorate of Technical Education (Synthetic Demo)"),
        (50, 134, 11, "Tender Title: Supply & Installation of 50 Desktop Workstations"),
        (50, 164, 11, "1. Key Dates & Earnest Money Deposit (EMD):"),
        (65, 186, 10, "- Bid Submission Deadline: 15-01-2027 at 15:00 HRS IST"),
        (65, 204, 10, "- Pre-Bid Query Deadline: 05-01-2027 at 17:00 HRS IST"),
        (65, 222, 10, "- EMD Amount: INR 2,50,000 (Exempted for valid MSE / Udyam Registered Bidders)"),
        (50, 254, 11, "2. Minimum Eligibility & Turnover:"),
        (65, 276, 10, "- Minimum Average Annual Turnover: INR 1.50 Crore over last 3 financial years"),
        (65, 294, 10, "- Similar Work Experience: At least 2 completed IT hardware supply orders"),
        (65, 312, 10, "  each of value >= INR 40,00,000 in the last 5 years."),
        (50, 344, 11, "3. Mandatory Supporting Documents:"),
        (65, 366, 10, "- Valid Udyam Registration Certificate (for MSME EMD exemption)"),
        (65, 384, 10, "- CA-certified Annual Turnover Certificate (FY 2023-24, 2024-25, 2025-26)"),
        (65, 402, 10, "- Work Completion Certificates with Order Value and Completion Date"),
        (65, 420, 10, "- Signed Non-Blacklisting Self-Declaration"),
    ]
    for x, y, size, text in lines_p1:
        page1.insert_text((x, y), text, fontsize=size, fontname="helv")

    page2 = doc.new_page(width=595, height=842)
    lines_p2 = [
        (50, 60, 13, "PAGE 2 - TECHNICAL & SUBMISSION INSTRUCTIONS (SYNTHETIC FIXTURE)"),
        (50, 95, 10, "- All uploaded certificates must be clearly legible and signed by authorized signatory."),
        (50, 115, 10, "- Conditional bids or incomplete experience proofs are liable for rejection."),
    ]
    for x, y, size, text in lines_p2:
        page2.insert_text((x, y), text, fontsize=size, fontname="helv")

    doc.save(str(output_path))
    doc.close()
    return output_path


if __name__ == "__main__":
    path = create_synthetic_tender_pdf()
    print(f"Generated synthetic tender PDF: {path}")

