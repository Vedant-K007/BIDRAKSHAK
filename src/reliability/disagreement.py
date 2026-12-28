"""Field-level disagreement detection between independent extraction attempts."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel

from extraction.schemas import ExtractedField, StructuredTenderExtraction

DisagreementKind = Literal[
    "AGREE_BOTH_EXTRACTED",
    "AGREE_BOTH_MISSING",
    "VALUE_MISMATCH",
    "STATUS_MISMATCH",
    "ONE_SIDE_MISSING",
    "AMBIGUOUS_INPUT",
]


class FieldDisagreement(BaseModel):
    """Comparison outcome for a single requirement field across two attempts."""

    requirement_id: str
    requirement_name: str
    kind: DisagreementKind
    attempt_1_value: Any | None = None
    attempt_2_value: Any | None = None
    attempt_1_status: str
    attempt_2_status: str
    requires_reread: bool = False
    details: str


def _normalize_for_compare(val: Any) -> str:
    if val is None:
        return ""
    return " ".join(str(val).strip().lower().split())


def compare_field(
    req_id: str,
    req_name: str,
    f1: ExtractedField,
    f2: ExtractedField,
) -> FieldDisagreement:
    """Compare two independent ExtractedField results at field level."""
    if f1.extraction_status == "AMBIGUOUS" or f2.extraction_status == "AMBIGUOUS":
        return FieldDisagreement(
            requirement_id=req_id,
            requirement_name=req_name,
            kind="AMBIGUOUS_INPUT",
            attempt_1_value=f1.value,
            attempt_2_value=f2.value,
            attempt_1_status=f1.extraction_status,
            attempt_2_status=f2.extraction_status,
            requires_reread=True,
            details="At least one extraction attempt marked this field AMBIGUOUS.",
        )

    if f1.extraction_status == "MISSING" and f2.extraction_status == "MISSING":
        return FieldDisagreement(
            requirement_id=req_id,
            requirement_name=req_name,
            kind="AGREE_BOTH_MISSING",
            attempt_1_value=None,
            attempt_2_value=None,
            attempt_1_status=f1.extraction_status,
            attempt_2_status=f2.extraction_status,
            requires_reread=False,
            details="Both independent attempts reported the requirement as not found.",
        )

    if (f1.extraction_status == "MISSING") != (f2.extraction_status == "MISSING"):
        return FieldDisagreement(
            requirement_id=req_id,
            requirement_name=req_name,
            kind="ONE_SIDE_MISSING",
            attempt_1_value=f1.value,
            attempt_2_value=f2.value,
            attempt_1_status=f1.extraction_status,
            attempt_2_status=f2.extraction_status,
            requires_reread=True,
            details="One attempt extracted a value while the other reported MISSING.",
        )

    if f1.extraction_status != f2.extraction_status:
        return FieldDisagreement(
            requirement_id=req_id,
            requirement_name=req_name,
            kind="STATUS_MISMATCH",
            attempt_1_value=f1.value,
            attempt_2_value=f2.value,
            attempt_1_status=f1.extraction_status,
            attempt_2_status=f2.extraction_status,
            requires_reread=True,
            details=f"Status mismatch: {f1.extraction_status} vs {f2.extraction_status}.",
        )

    if _normalize_for_compare(f1.value) != _normalize_for_compare(f2.value):
        return FieldDisagreement(
            requirement_id=req_id,
            requirement_name=req_name,
            kind="VALUE_MISMATCH",
            attempt_1_value=f1.value,
            attempt_2_value=f2.value,
            attempt_1_status=f1.extraction_status,
            attempt_2_status=f2.extraction_status,
            requires_reread=True,
            details=f"Value mismatch: '{f1.value}' vs '{f2.value}'.",
        )

    return FieldDisagreement(
        requirement_id=req_id,
        requirement_name=req_name,
        kind="AGREE_BOTH_EXTRACTED",
        attempt_1_value=f1.value,
        attempt_2_value=f2.value,
        attempt_1_status=f1.extraction_status,
        attempt_2_status=f2.extraction_status,
        requires_reread=False,
        details="Both independent attempts extracted matching values (still requires evidence & rule validation).",
    )


def compare_extractions(
    attempt_1: StructuredTenderExtraction,
    attempt_2: StructuredTenderExtraction,
) -> list[FieldDisagreement]:
    """Compare all scalar requirement fields between two independent extractions."""
    results: list[FieldDisagreement] = []
    for sec_name in ("identity", "timeline", "financial", "technical"):
        sec_1 = getattr(attempt_1, sec_name)
        sec_2 = getattr(attempt_2, sec_name)
        for fname in type(sec_1).model_fields:
            req_id = f"{sec_name}.{fname}"
            req_name = fname.replace("_", " ").title()
            results.append(
                compare_field(req_id, req_name, getattr(sec_1, fname), getattr(sec_2, fname))
            )
    return results

