"""Deterministic validation rules for Phase 2 extracted tender entities."""

from __future__ import annotations

from extraction.schemas import ExtractedField, StructuredTenderExtraction


def validate_extracted_field(field_name: str, field: ExtractedField) -> list[str]:
    """Return a list of validation error messages for a single ExtractedField."""
    errors: list[str] = []
    if field.extraction_status == "EXTRACTED":
        if field.value is None:
            errors.append(f"{field_name}: EXTRACTED field has null value.")
        if not field.source_document:
            errors.append(f"{field_name}: EXTRACTED field missing source_document.")
        if field.page_number is None:
            errors.append(f"{field_name}: EXTRACTED field missing page_number.")
        if not (field.source_text or "").strip():
            errors.append(f"{field_name}: EXTRACTED field missing source_text.")
    elif field.extraction_status == "MISSING":
        if field.value is not None:
            errors.append(f"{field_name}: MISSING field must have value=None.")
    return errors


def validate_tender_extraction(extraction: StructuredTenderExtraction) -> list[str]:
    """Validate all categories of a StructuredTenderExtraction."""
    errors: list[str] = []

    scalar_sections = [
        ("identity", extraction.identity),
        ("timeline", extraction.timeline),
        ("financial", extraction.financial),
        ("technical", extraction.technical),
    ]
    for sec_name, sec_model in scalar_sections:
        for fname in type(sec_model).model_fields:
            field_obj = getattr(sec_model, fname)
            errors.extend(validate_extracted_field(f"{sec_name}.{fname}", field_obj))

    list_sections = [
        ("mandatory_documents", extraction.mandatory_documents),
        ("additional_conditions", extraction.additional_conditions),
    ]
    for sec_name, sec_model in list_sections:
        for fname in type(sec_model).model_fields:
            items: list[ExtractedField] = getattr(sec_model, fname)
            for idx, item in enumerate(items):
                errors.extend(validate_extracted_field(f"{sec_name}.{fname}[{idx}]", item))

    return errors

