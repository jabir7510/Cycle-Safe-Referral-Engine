"""
Pydantic schemas for user-related API requests and responses.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserStatus


class UserCreate(BaseModel):
    """Payload to create a new user (no referral yet)."""
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    """Full user record returned by the API."""
    user_id: UUID
    email: str
    name: str
    referral_code: str
    reward_balance: Decimal
    status: UserStatus
    is_root: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class RecentUserOut(BaseModel):
    user_id: UUID
    email: str
    name: str
    referral_code: str
    reward_balance: Decimal
    status: UserStatus
    is_root: bool
    referrer_id: Optional[UUID] = None
    referrer_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Graph explorer schemas ────────────────────────────────────────────────────

class GraphNode(BaseModel):
    user_id: str
    name: str
    email: str
    status: str
    depth: int
    reward_balance: float


class GraphEdge(BaseModel):
    source: str
    target: str
    referral_id: str
    is_primary: bool
    created_at: str


class UserGraphResponse(BaseModel):
    root_user: GraphNode
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    total_nodes: int
    max_depth: int


# ── Reward summary schema ─────────────────────────────────────────────────────

class UserRewardsResponse(BaseModel):
    user_id: UUID
    total_balance: Decimal
    transactions: List[dict]
