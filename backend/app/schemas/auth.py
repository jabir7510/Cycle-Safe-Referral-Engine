from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserStatus


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class AuthUserOut(BaseModel):
    user_id: UUID
    email: str
    name: str
    status: UserStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthUserOut


class LogoutResponse(BaseModel):
    success: bool
    detail: str


class TokenPayload(BaseModel):
    sub: str
    email: str
    jti: str
    exp: int
