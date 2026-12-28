"""Deterministic Indian currency and date normalizers.

Original raw text is always preserved; normalized fields are stored separately
and left as None whenever the input is ambiguous.
"""

from __future__ import annotations

import re
from datetime import datetime

from extraction.schemas import NormalizedCurrency, NormalizedDate

_CURRENCY_MULTIPLIERS: dict[str, float] = {
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
    "cr": 10_000_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "thousand": 1_000.0,
}

_CURRENCY_RE = re.compile(
    r"(?:(?:INR|Rs\.?|₹)\s*)?(\d[\d,]*(?:\.\d+)?)\s*"
    r"(crores?|cr|lakhs?|lacs?|thousand)?",
    re.IGNORECASE,
)

_DATE_TIME_RE = re.compile(
    r"(\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|"
    r"\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})"
    r"(?:[,\s]+(?:at\s+)?(\d{1,2}:\d{2})(?:\s*(?:HRS|IST|AM|PM))*)?",
    re.IGNORECASE,
)

_DATE_FORMATS = ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d", "%d %B %Y", "%d %b %Y")


def normalize_indian_currency(raw_text: str) -> NormalizedCurrency:
    """Parse an Indian currency string without altering raw_text."""
    cleaned = raw_text.strip()
    if not cleaned:
        return NormalizedCurrency(raw_text=raw_text, amount_inr=None, unit_detected=None)

    match = _CURRENCY_RE.search(cleaned)
    if not match:
        return NormalizedCurrency(raw_text=raw_text, amount_inr=None, unit_detected=None)

    num_str = match.group(1).replace(",", "")
    unit_raw = match.group(2)
    try:
        base_val = float(num_str)
    except ValueError:
        return NormalizedCurrency(raw_text=raw_text, amount_inr=None, unit_detected=None)

    multiplier = 1.0
    unit_detected = "INR"
    if unit_raw:
        unit_key = unit_raw.lower()
        multiplier = _CURRENCY_MULTIPLIERS.get(unit_key, 1.0)
        unit_detected = unit_raw

    return NormalizedCurrency(
        raw_text=raw_text,
        amount_inr=round(base_val * multiplier, 2),
        unit_detected=unit_detected,
    )


def normalize_tender_date(raw_text: str) -> NormalizedDate:
    """Parse a tender date/datetime string without altering raw_text."""
    cleaned = raw_text.strip()
    if not cleaned:
        return NormalizedDate(raw_text=raw_text, iso_date=None, iso_datetime=None)

    match = _DATE_TIME_RE.search(cleaned)
    if not match:
        return NormalizedDate(raw_text=raw_text, iso_date=None, iso_datetime=None)

    date_part = re.sub(r"\s+", " ", match.group(1).strip())
    time_part = match.group(2)

    parsed_date = None
    for fmt in _DATE_FORMATS:
        try:
            parsed_date = datetime.strptime(date_part, fmt).date()
            break
        except ValueError:
            continue

    if parsed_date is None:
        return NormalizedDate(raw_text=raw_text, iso_date=None, iso_datetime=None)

    iso_date = parsed_date.isoformat()
    iso_datetime = None
    if time_part:
        try:
            parsed_time = datetime.strptime(time_part, "%H:%M").time()
            iso_datetime = f"{iso_date}T{parsed_time.strftime('%H:%M:00')}"
        except ValueError:
            iso_datetime = None

    return NormalizedDate(
        raw_text=raw_text,
        iso_date=iso_date,
        iso_datetime=iso_datetime,
    )

