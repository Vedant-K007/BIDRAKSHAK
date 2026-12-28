"""Pydantic schemas for MSME BusinessProfile."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BusinessProfileUpsert(BaseModel):
    business_name: str = Field(min_length=2, max_length=255)
    registration_number: str | None = Field(default=None, max_length=100)
    business_address: str | None = Field(default=None, max_length=1000)
    contact_details: str | None = Field(default=None, max_length=255)
    business_category: str | None = Field(default=None, max_length=100)
    udyam_registration_number: str | None = Field(default=None, max_length=100)
    msme_category: str | None = Field(default=None, max_length=50)


class BusinessProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    business_name: str
    registration_number: str | None = None
    business_address: str | None = None
    contact_details: str | None = None
    business_category: str | None = None
    udyam_registration_number: str | None = None
    msme_category: str | None = None
    eligibility_note: str = (
        "MSME/Udyam registration does not automatically grant tender eligibility or EMD exemption."
    )
    created_at: datetime
    updated_at: datetime

