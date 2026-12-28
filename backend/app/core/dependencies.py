"""FastAPI authentication and authorization dependencies."""

from __future__ import annotations

import os
import uuid

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppHTTPException
from app.core.security import decode_token, hash_password
from app.database.session import get_db
from app.models.user import User

_BEARER = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_BEARER),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate Bearer JWT access token and return the authenticated active User."""
    if credentials is None or not credentials.credentials:
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            error_code="UNAUTHENTICATED",
        )

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = uuid.UUID(str(payload["sub"]))
    except (JWTError, ValueError):
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
            error_code="INVALID_TOKEN",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None and os.getenv("VERCEL") == "1" and payload.get("email"):
        email = str(payload["email"]).strip().lower()
        by_email = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if by_email is not None:
            user = by_email
        else:
            user = User(
                id=user_id,
                email=email,
                hashed_password=hash_password(str(uuid.uuid4())),
                full_name=str(payload.get("full_name") or email),
                is_active=True,
            )
            db.add(user)
            await db.flush()
    if user is None or not user.is_active:
        raise AppHTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
            error_code="USER_INACTIVE",
        )
    return user

