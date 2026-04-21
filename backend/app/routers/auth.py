from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_db
from app.dependencies import get_current_user, get_raw_token
from app.models.user import User
from app.schemas.auth import LogoutResponse, LoginRequest, TokenResponse
from app.security import blacklist_key, create_access_token, ttl_from_exp, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token, expires_in = create_access_token(user.user_id, user.email)
    return TokenResponse(access_token=token, expires_in=expires_in, user=user)


@router.post("/logout", response_model=LogoutResponse)
async def logout(
    current_user: User = Depends(get_current_user),
    token: str = Depends(get_raw_token),
):
    payload = current_user._token_payload  # type: ignore[attr-defined]
    redis_client = current_user._redis_client  # type: ignore[attr-defined]
    await redis_client.setex(blacklist_key(payload.jti), ttl_from_exp(payload.exp), "1")
    return LogoutResponse(success=True, detail="Logged out successfully")
