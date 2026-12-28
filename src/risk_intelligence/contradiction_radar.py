"""Contradiction Radar: detects discrepancies across bidder documents."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

from extraction.normalizers import normalize_indian_currency, normalize_tender_date

ContradictionSeverity = Literal["GENUINE_CONTRADICTION", "HARMLESS_VARIATION"]


class BidderDocumentClaims(BaseModel):
    """Structured claims extracted from a single bidder supporting document."""

    document_name: str
    page_number: int = Field(ge=1)
    business_name: str | None = None
    registration_numbers: dict[str, str] = Field(default_factory=dict)  # e.g. {"GSTIN": "...", "UDYAM": "..."}
    address: str | None = None
    financial_figures: dict[str, str] = Field(default_factory=dict)  # e.g. {"FY2025_TURNOVER": "INR 1.50 Cr"}
    project_values: dict[str, str] = Field(default_factory=dict)
    project_dates: dict[str, str] = Field(default_factory=dict)
    certificate_details: dict[str, str] = Field(default_factory=dict)


class ContradictionFinding(BaseModel):
    """Comparison finding between two bidder documents."""

    field_category: str
    field_key: str
    severity: ContradictionSeverity
    document_a: str
    page_a: int
    value_a: str
    document_b: str
    page_b: int
    value_b: str
    explanation: str


def _normalize_business_name(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[.,&\-/()]+", " ", s)
    replacements = {
        "private limited": "pvt ltd",
        "pvt limited": "pvt ltd",
        "p ltd": "pvt ltd",
        "limited": "ltd",
        "m/s": "",
        "ms": "",
    }
    for k, v in replacements.items():
        s = re.sub(rf"\b{re.escape(k)}\b", v, s)
    return " ".join(s.split())


def _normalize_alnum(val: str) -> str:
    return re.sub(r"[^a-z0-9]", "", val.lower())


def _normalize_address(addr: str) -> str:
    s = re.sub(r"[^a-z0-9\s]", " ", addr.lower())
    s = re.sub(r"\broad\b", "rd", s)
    s = re.sub(r"\bstreet\b", "st", s)
    return " ".join(s.split())


class ContradictionRadar:
    """Compares claims across bidder documents, separating real conflicts from formatting noise."""

    def analyze(self, docs: list[BidderDocumentClaims]) -> list[ContradictionFinding]:
        findings: list[ContradictionFinding] = []
        for i in range(len(docs)):
            for j in range(i + 1, len(docs)):
                a, b = docs[i], docs[j]
                findings.extend(self._compare_pair(a, b))
        return findings

    def _compare_pair(self, a: BidderDocumentClaims, b: BidderDocumentClaims) -> list[ContradictionFinding]:
        out: list[ContradictionFinding] = []

        # 1. Business names
        if a.business_name and b.business_name and a.business_name.strip() != b.business_name.strip():
            na, nb = _normalize_business_name(a.business_name), _normalize_business_name(b.business_name)
            sev: ContradictionSeverity = "HARMLESS_VARIATION" if na == nb else "GENUINE_CONTRADICTION"
            out.append(
                ContradictionFinding(
                    field_category="business_name",
                    field_key="business_name",
                    severity=sev,
                    document_a=a.document_name,
                    page_a=a.page_number,
                    value_a=a.business_name,
                    document_b=b.document_name,
                    page_b=b.page_number,
                    value_b=b.business_name,
                    explanation=(
                        "Harmless punctuation/abbreviation variation (e.g., Pvt. Ltd. vs Private Limited)."
                        if sev == "HARMLESS_VARIATION"
                        else f"Business names differ materially: '{a.business_name}' vs '{b.business_name}'."
                    ),
                )
            )

        # 2. Registration numbers
        for key in set(a.registration_numbers) & set(b.registration_numbers):
            va, vb = a.registration_numbers[key], b.registration_numbers[key]
            if va.strip() != vb.strip():
                sev = "HARMLESS_VARIATION" if _normalize_alnum(va) == _normalize_alnum(vb) else "GENUINE_CONTRADICTION"
                out.append(
                    ContradictionFinding(
                        field_category="registration_number",
                        field_key=key,
                        severity=sev,
                        document_a=a.document_name,
                        page_a=a.page_number,
                        value_a=va,
                        document_b=b.document_name,
                        page_b=b.page_number,
                        value_b=vb,
                        explanation=(
                            f"Spacing/hyphen formatting difference in {key}."
                            if sev == "HARMLESS_VARIATION"
                            else f"Conflicting {key} registration numbers across documents."
                        ),
                    )
                )

        # 3. Addresses
        if a.address and b.address and a.address.strip() != b.address.strip():
            sev = "HARMLESS_VARIATION" if _normalize_address(a.address) == _normalize_address(b.address) else "GENUINE_CONTRADICTION"
            out.append(
                ContradictionFinding(
                    field_category="address",
                    field_key="address",
                    severity=sev,
                    document_a=a.document_name,
                    page_a=a.page_number,
                    value_a=a.address,
                    document_b=b.document_name,
                    page_b=b.page_number,
                    value_b=b.address,
                    explanation=(
                        "Minor address punctuation/abbreviation variation."
                        if sev == "HARMLESS_VARIATION"
                        else "Registered addresses differ materially across bidder documents."
                    ),
                )
            )

        # 4. Financial figures & Project values
        for cat, getter in (
            ("financial_figure", lambda d: d.financial_figures),
            ("project_value", lambda d: d.project_values),
        ):
            map_a, map_b = getter(a), getter(b)
            for key in set(map_a) & set(map_b):
                va, vb = map_a[key], map_b[key]
                if va.strip() != vb.strip():
                    ca = normalize_indian_currency(va).amount_inr
                    cb = normalize_indian_currency(vb).amount_inr
                    same_num = ca is not None and cb is not None and abs(ca - cb) < 1e-2
                    sev = "HARMLESS_VARIATION" if same_num else "GENUINE_CONTRADICTION"
                    out.append(
                        ContradictionFinding(
                            field_category=cat,
                            field_key=key,
                            severity=sev,
                            document_a=a.document_name,
                            page_a=a.page_number,
                            value_a=va,
                            document_b=b.document_name,
                            page_b=b.page_number,
                            value_b=vb,
                            explanation=(
                                f"Equivalent monetary amount formatted differently ({va} == {vb})."
                                if sev == "HARMLESS_VARIATION"
                                else f"Conflicting {cat} for '{key}': '{va}' vs '{vb}'."
                            ),
                        )
                    )

        # 5. Project dates
        for key in set(a.project_dates) & set(b.project_dates):
            va, vb = a.project_dates[key], b.project_dates[key]
            if va.strip() != vb.strip():
                da = normalize_tender_date(va).iso_date
                db = normalize_tender_date(vb).iso_date
                same_date = da is not None and db is not None and da == db
                sev = "HARMLESS_VARIATION" if same_date else "GENUINE_CONTRADICTION"
                out.append(
                    ContradictionFinding(
                        field_category="project_date",
                        field_key=key,
                        severity=sev,
                        document_a=a.document_name,
                        page_a=a.page_number,
                        value_a=va,
                        document_b=b.document_name,
                        page_b=b.page_number,
                        value_b=vb,
                        explanation=(
                            f"Equivalent date in different format ({va} == {vb})."
                            if sev == "HARMLESS_VARIATION"
                            else f"Conflicting date for '{key}': '{va}' vs '{vb}'."
                        ),
                    )
                )

        # 6. Certificate details
        for key in set(a.certificate_details) & set(b.certificate_details):
            va, vb = a.certificate_details[key], b.certificate_details[key]
            if " ".join(va.lower().split()) != " ".join(vb.lower().split()):
                out.append(
                    ContradictionFinding(
                        field_category="certificate_detail",
                        field_key=key,
                        severity="GENUINE_CONTRADICTION",
                        document_a=a.document_name,
                        page_a=a.page_number,
                        value_a=va,
                        document_b=b.document_name,
                        page_b=b.page_number,
                        value_b=vb,
                        explanation=f"Conflicting certificate detail '{key}': '{va}' vs '{vb}'.",
                    )
                )

        return out

