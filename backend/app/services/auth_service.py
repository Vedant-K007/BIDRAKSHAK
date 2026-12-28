"""Authentication service for registration, login, refresh rotation, and logout."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppHTTPException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.user import RefreshToken, User
from app.schemas.auth import TokenResponse


async def register_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    full_name: str,
) -> User:
    normalized_email = email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none() is not None:
        raise AppHTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
            error_code="EMAIL_ALREADY_EXISTS",
        )

    user = User(
        email=normalized_email,
        hashed_password=hash_password(password),
        full_name=full_name.strip(),
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def issue_tokens_for_user(db: AsyncSession, user: User) -> TokenResponse:
    settings = get_settings()
    access = create_access_token(
        str(user.id),
        extra_claims={"email": user.email, "full_name": user.full_name},
    )
    refresh, expires_at = create_refresh_token(str(user.id))
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(refresh),
            expires_at=expires_at,
            revoked=False,
        )
    )
    await db.flush()
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in_minutes=settings.access_token_expire_minutes,
    )


async def login_user(db: AsyncSession, *, email: str, password: str) -> TokenResponse:
    normalized_email = email.strip().lower()
    res = await db.execute(select(User).where(User.email == normalized_email))
    user = res.scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            error_code="INVALID_CREDENTIALS",
        )
    if not user.is_active:
        raise AppHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
            error_code="USER_DISABLED",
        )
    return await issue_tokens_for_user(db, user)


async def refresh_tokens(db: AsyncSession, *, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
        user_id = uuid.UUID(str(payload["sub"]))
    except (JWTError, ValueError):
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
            error_code="INVALID_REFRESH_TOKEN",
        )

    token_h = hash_token(refresh_token)
    res = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_h))
    stored = res.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if stored is None or stored.revoked:
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or is unknown.",
            error_code="REVOKED_REFRESH_TOKEN",
        )
    exp = stored.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now:
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
            error_code="EXPIRED_REFRESH_TOKEN",
        )

    stored.revoked = True
    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalar_one_or_none()
    if user is None or not user.is_active:
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
            error_code="USER_INACTIVE",
        )
    return await issue_tokens_for_user(db, user)


async def revoke_refresh_token(db: AsyncSession, *, refresh_token: str) -> None:
    token_h = hash_token(refresh_token)
    res = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_h))
    stored = res.scalar_one_or_none()
    if stored is not None:
        stored.revoked = True
        await db.flush()

