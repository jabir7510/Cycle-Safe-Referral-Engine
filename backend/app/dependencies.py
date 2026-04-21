"""
FastAPI dependencies — resolves shared resources per request.

Keeps routers clean: they just declare `Depends(get_referral_service)`.
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import redis.asyncio as aioredis

from app.db.postgres import get_db
from app.db.redis import get_redis
from app.models.user import User
from app.security import blacklist_key, decode_access_token
from app.services.referral_service import ReferralService
from app.websocket.manager import WSManager, ws_manager

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_referral_service(
    db: AsyncSession = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> ReferralService:
    return ReferralService(db, redis_client)


def get_ws_manager() -> WSManager:
    """Return the shared WSManager singleton."""
    return ws_manager


async def get_raw_token(token: str = Depends(oauth2_scheme)) -> str:
    return token


async def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
    redis_client: aioredis.Redis = Depends(get_redis),
) -> User:
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    if await redis_client.get(blacklist_key(payload.jti)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has been logged out")

    user = await db.scalar(select(User).where(User.user_id == payload.sub))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    user._token_payload = payload  # type: ignore[attr-defined]
    user._redis_client = redis_client  # type: ignore[attr-defined]
    request.state.current_user = user
    return user
