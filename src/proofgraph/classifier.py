"""Supporting document classification and currency/validity assessment."""

from __future__ import annotations

from datetime import date, datetime

from extraction.normalizers import normalize_tender_date
from proofgraph.schemas import CurrencyStatus, SupportingDocCategory

_CATEGORY_KEYWORDS: list[tuple[SupportingDocCategory, tuple[str, ...]]] = [
    ("UDYAM_CERTIFICATE", ("udyam", "msme", "mse", "udyog aadhaar")),
    ("TURNOVER_CERTIFICATE", ("turnover", "ca certified", "chartered accountant", "udin")),
    ("WORK_COMPLETION_CERTIFICATE", ("work completion", "completion certificate", "work order", "satisfactorily completed")),
    ("SELF_DECLARATION", ("self-declaration", "self declaration", "non-blacklisting", "affidavit")),
    ("FINANCIAL_STATEMENT", ("balance sheet", "profit and loss", "audited financial", "net worth", "itr")),
    ("EMD_PROOF", ("emd", "earnest money", "bid security", "bank guarantee", "dd")),
    ("REGISTRATION_CERTIFICATE", ("gst", "pan", "incorporation", "registration certificate", "iso")),
    ("TECHNICAL_DOCUMENT", ("datasheet", "brochure", "technical specification", "oem authorization")),
]


def classify_supporting_document(document_name: str, extracted_text: str) -> SupportingDocCategory:
    """Classify a bidder supporting document deterministically from name and text."""
    combined = f"{document_name} {extracted_text}".lower()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(kw in combined for kw in keywords):
            return category
    return "OTHER"


def assess_evidence_currency(
    valid_until_raw: str | None,
    *,
    reference_date: date | None = None,
    expiring_soon_days: int = 30,
) -> CurrencyStatus:
    """Assess whether supporting evidence is current, expired, or unknown."""
    if not valid_until_raw or not valid_until_raw.strip():
        return "UNKNOWN"

    parsed = normalize_tender_date(valid_until_raw)
    if not parsed.iso_date:
        return "UNKNOWN"

    expiry = datetime.strptime(parsed.iso_date, "%Y-%m-%d").date()
    ref = reference_date or date.today()
    delta_days = (expiry - ref).days
    if delta_days < 0:
        return "EXPIRED"
    if delta_days <= expiring_soon_days:
        return "EXPIRING_SOON"
    return "CURRENT"

