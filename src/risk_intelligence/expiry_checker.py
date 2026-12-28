"""Certificate Expiry Checker against tender submission/validity deadline."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from extraction.normalizers import normalize_tender_date
from reliability.decision_engine import DecisionState


class CertificateExpiryInput(BaseModel):
    """Certificate validity metadata extracted from bidder documents."""

    certificate_name: str
    document_name: str
    page_number: int = Field(ge=1)
    expiry_date_raw: str | None = None


class CertificateExpiryResult(BaseModel):
    """Expiry check outcome for a single certificate."""

    certificate_name: str
    expiry_date: str | None = None
    applicable_tender_date: str | None = None
    status: Literal["VALID", "EXPIRED", "NEEDS_REVIEW"]
    evidence_document: str
    evidence_page: int
    required_action: str
    decision: DecisionState


class CertificateExpiryChecker:
    """Checks certificate validity dates against the applicable tender deadline."""

    def check(
        self,
        certificates: list[CertificateExpiryInput],
        *,
        applicable_tender_date_raw: str | None,
    ) -> list[CertificateExpiryResult]:
        tender_norm = normalize_tender_date(applicable_tender_date_raw or "")
        tender_date = (
            datetime.strptime(tender_norm.iso_date, "%Y-%m-%d").date()
            if tender_norm.iso_date
            else None
        )

        results: list[CertificateExpiryResult] = []
        for cert in certificates:
            if not cert.expiry_date_raw or not cert.expiry_date_raw.strip():
                results.append(
                    CertificateExpiryResult(
                        certificate_name=cert.certificate_name,
                        expiry_date=None,
                        applicable_tender_date=applicable_tender_date_raw,
                        status="NEEDS_REVIEW",
                        evidence_document=cert.document_name,
                        evidence_page=cert.page_number,
                        required_action="Verify certificate validity/expiry date manually (not stated).",
                        decision="SEND_FOR_REVIEW",
                    )
                )
                continue

            cert_norm = normalize_tender_date(cert.expiry_date_raw)
            if not cert_norm.iso_date or tender_date is None:
                results.append(
                    CertificateExpiryResult(
                        certificate_name=cert.certificate_name,
                        expiry_date=cert.expiry_date_raw,
                        applicable_tender_date=applicable_tender_date_raw,
                        status="NEEDS_REVIEW",
                        evidence_document=cert.document_name,
                        evidence_page=cert.page_number,
                        required_action="Date format unclear or tender deadline missing; verify validity manually.",
                        decision="SEND_FOR_REVIEW",
                    )
                )
                continue

            cert_date = datetime.strptime(cert_norm.iso_date, "%Y-%m-%d").date()
            if cert_date < tender_date:
                results.append(
                    CertificateExpiryResult(
                        certificate_name=cert.certificate_name,
                        expiry_date=cert.expiry_date_raw,
                        applicable_tender_date=applicable_tender_date_raw,
                        status="EXPIRED",
                        evidence_document=cert.document_name,
                        evidence_page=cert.page_number,
                        required_action=f"Renew '{cert.certificate_name}' before {applicable_tender_date_raw}.",
                        decision="SEND_FOR_REVIEW",
                    )
                )
            else:
                results.append(
                    CertificateExpiryResult(
                        certificate_name=cert.certificate_name,
                        expiry_date=cert.expiry_date_raw,
                        applicable_tender_date=applicable_tender_date_raw,
                        status="VALID",
                        evidence_document=cert.document_name,
                        evidence_page=cert.page_number,
                        required_action="No action required; valid through applicable tender date.",
                        decision="ACCEPT",
                    )
                )
        return results

