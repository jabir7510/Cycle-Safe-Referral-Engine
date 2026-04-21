from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.dependencies import get_current_user
from app.models.user import UserStatus
from app.routers.auth import login, logout
from app.schemas.auth import LoginRequest
from app.security import create_access_token, hash_password


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials():
    db = AsyncMock()
    db.scalar = AsyncMock(
        return_value=SimpleNamespace(
            user_id=uuid.uuid4(),
            email="admin@referral.example.com",
            password_hash=hash_password("Different123!"),
            name="Admin User",
            status=UserStatus.ACTIVE,
            created_at=datetime.now(timezone.utc),
        )
    )

    with pytest.raises(HTTPException) as exc:
        await login(
            LoginRequest(email="admin@referral.example.com", password="Referral123!"),
            db=db,
        )

    assert exc.value.status_code == 401
    assert exc.value.detail == "Invalid email or password"


@pytest.mark.asyncio
async def test_login_returns_bearer_token_and_user():
    user = SimpleNamespace(
        user_id=uuid.uuid4(),
        email="admin@referral.example.com",
        password_hash=hash_password("Referral123!"),
        name="Admin User",
        status=UserStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
    )
    db = AsyncMock()
    db.scalar = AsyncMock(return_value=user)

    result = await login(
        LoginRequest(email="admin@referral.example.com", password="Referral123!"),
        db=db,
    )

    assert result.token_type == "bearer"
    assert result.expires_in > 0
    assert result.user.email == "admin@referral.example.com"
    assert result.access_token


@pytest.mark.asyncio
async def test_logout_blacklists_current_token():
    redis_client = AsyncMock()
    payload = SimpleNamespace(jti="token-123", exp=int(datetime.now(timezone.utc).timestamp()) + 3600)
    current_user = SimpleNamespace(_token_payload=payload, _redis_client=redis_client)

    result = await logout(current_user=current_user, token="ignored")

    assert result.success is True
    redis_client.setex.assert_awaited_once()
    args = redis_client.setex.await_args.args
    assert args[0] == "auth:blacklist:token-123"
    assert args[1] > 0
    assert args[2] == "1"


@pytest.mark.asyncio
async def test_get_current_user_rejects_blacklisted_token():
    user_id = uuid.uuid4()
    token, _ = create_access_token(user_id, "admin@referral.example.com")
    request = Request({"type": "http", "headers": []})
    db = AsyncMock()
    redis_client = AsyncMock()
    redis_client.get = AsyncMock(return_value="1")

    with pytest.raises(HTTPException) as exc:
        await get_current_user(
            request=request,
            token=token,
            db=db,
            redis_client=redis_client,
        )

    assert exc.value.status_code == 401
    assert exc.value.detail == "Token has been logged out"
