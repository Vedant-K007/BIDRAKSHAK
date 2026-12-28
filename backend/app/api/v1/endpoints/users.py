"""User BusinessProfile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.exceptions import AppHTTPException, ErrorResponse
from app.database.session import get_db
from app.models.business_profile import BusinessProfile
from app.models.user import User
from app.schemas.user import BusinessProfileResponse, BusinessProfileUpsert

router = APIRouter(prefix="/users", tags=["Business Profile"])


@router.get(
    "/profile",
    response_model=BusinessProfileResponse,
    summary="Get the authenticated user's MSME business profile",
    responses={401: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BusinessProfileResponse:
    res = await db.execute(
        select(BusinessProfile).where(BusinessProfile.user_id == current_user.id)
    )
    profile = res.scalar_one_or_none()
    if profile is None:
        raise AppHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business profile not found for this user.",
            error_code="PROFILE_NOT_FOUND",
        )
    return BusinessProfileResponse.model_validate(profile)


@router.put(
    "/profile",
    response_model=BusinessProfileResponse,
    summary="Create or update the authenticated user's MSME business profile",
    responses={401: {"model": ErrorResponse}},
)
async def upsert_profile(
    payload: BusinessProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BusinessProfileResponse:
    res = await db.execute(
        select(BusinessProfile).where(BusinessProfile.user_id == current_user.id)
    )
    profile = res.scalar_one_or_none()
    if profile is None:
        profile = BusinessProfile(user_id=current_user.id, **payload.model_dump())
        db.add(profile)
    else:
        for k, v in payload.model_dump().items():
            setattr(profile, k, v)
    await db.flush()
    await db.refresh(profile)
    return BusinessProfileResponse.model_validate(profile)

