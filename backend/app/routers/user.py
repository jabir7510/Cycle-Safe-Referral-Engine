"""
User router — /user

POST /user/                      — create a new user (no referral)
GET  /user/{user_id}/graph       — PostgreSQL Recursive CTE referral graph
GET  /user/{user_id}/rewards     — reward transaction history
"""
from __future__ import annotations

import random
import string
import uuid
from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import aliased
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_db
from app.models.reward import RewardTransaction
from app.models.user import User, UserStatus
from app.security import hash_password
from app.schemas.user import (
    GraphEdge,
    GraphNode,
    RecentUserOut,
    UserCreate,
    UserGraphResponse,
    UserOut,
    UserRewardsResponse,
)

router = APIRouter(prefix="/user", tags=["user"])


def _make_code(length: int = 8) -> str:
    """Generate a random uppercase alphanumeric referral code."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


@router.post("/", response_model=UserOut, status_code=201)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new root user with a unique referral code.
    """
    existing_email = await db.scalar(select(User).where(User.email == payload.email))
    if existing_email:
        raise HTTPException(status_code=409, detail="A user with this email already exists")

    # Retry code generation on collision (very rare)
    code = None
    for _ in range(5):
        code = _make_code()
        existing = await db.scalar(select(User).where(User.referral_code == code))
        if not existing:
            break
    else:
        raise HTTPException(status_code=500, detail="Failed to generate a unique referral code")

    user = User(
        user_id=uuid.uuid4(),
        email=payload.email,
        name=payload.name,
        referral_code=code,
        reward_balance=Decimal("0.00"),
        status=UserStatus.ACTIVE,
        is_root=True,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        message = str(getattr(exc, "orig", exc)).lower()
        if "ix_users_email" in message or "users_email_key" in message or "email" in message:
            raise HTTPException(status_code=409, detail="A user with this email already exists") from exc
        if "referral_code" in message:
            raise HTTPException(status_code=409, detail="Generated referral code collided, please try again") from exc
        raise
    await db.refresh(user)

    return user


@router.get("/recent", response_model=List[RecentUserOut])
async def get_recent_users(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Return recent users with their referrer names for simulator/testing visibility."""
    limit = max(1, min(limit, 100))
    referrer = aliased(User)
    result = await db.execute(
        select(User, referrer.name.label("referrer_name"))
        .join(referrer, User.referrer_id == referrer.user_id, isouter=True)
        .order_by(User.created_at.desc())
        .limit(limit)
    )

    rows = result.all()
    return [
        RecentUserOut(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            referral_code=user.referral_code,
            reward_balance=user.reward_balance,
            status=user.status,
            is_root=user.is_root,
            referrer_id=user.referrer_id,
            referrer_name=referrer_name,
            created_at=user.created_at,
        )
        for user, referrer_name in rows
    ]


@router.get("/{user_id}/graph", response_model=UserGraphResponse)
async def get_user_graph(
    user_id: uuid.UUID,
    depth: int = 3,
    db: AsyncSession = Depends(get_db),
):
    """
    Return the referral DAG rooted at the given user, up to `depth` levels.

    Strategy:
      1. Fetch downstream graph structure using Postgres RECURSIVE CTE on the `referrals` table.
      2. Hydrate user details (name, email, balance, status) from Postgres `users` table.
    """
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    depth = max(1, min(depth, 6))  # Clamp to safe range

    graph_query = text("""
    WITH RECURSIVE descendants AS (
        -- Base: Direct referrals of the root
        SELECT new_user_id AS child_id, referrer_id AS ancestor_id, referral_id, is_primary, created_at, 1 AS hop
        FROM referrals
        WHERE referrer_id = :user_id AND lower(status::text) = 'valid'

        UNION ALL

        -- Recursive component
        SELECT r.new_user_id, r.referrer_id, r.referral_id, r.is_primary, r.created_at, d.hop + 1
        FROM referrals r
        JOIN descendants d ON r.referrer_id = d.child_id
        WHERE d.hop < :max_depth AND lower(r.status::text) = 'valid'
    )
    SELECT child_id, ancestor_id, referral_id, is_primary, created_at, hop
    FROM descendants
    LIMIT 300;
    """)

    result = await db.execute(graph_query, {"user_id": user_id, "max_depth": depth})
    records = result.fetchall()

    # Collect all user IDs we need to hydrate
    all_ids: set[str] = {str(user_id)}
    for rec in records:
        all_ids.add(str(rec.child_id))
        all_ids.add(str(rec.ancestor_id))

    db_users = await db.scalars(
        select(User).where(User.user_id.in_([uuid.UUID(uid) for uid in all_ids]))
    )
    users_by_id: dict[str, User] = {str(u.user_id): u for u in db_users}

    # Build graph response
    nodes_map: dict[str, GraphNode] = {}
    edges: List[GraphEdge] = []
    depths: dict[str, int] = {str(user_id): 0}

    root_node = GraphNode(
        user_id=str(user_id),
        name=user.name,
        email=user.email,
        status=user.status.value,
        depth=0,
        reward_balance=float(user.reward_balance),
    )
    nodes_map[str(user_id)] = root_node

    for rec in records:
        cid = str(rec.child_id)
        aid = str(rec.ancestor_id)
        depth_for_node = int(rec.hop)
        depths[cid] = min(depths.get(cid, depth_for_node), depth_for_node)

        if cid not in nodes_map and cid in users_by_id:
            u = users_by_id[cid]
            nodes_map[cid] = GraphNode(
                user_id=cid,
                name=u.name,
                email=u.email,
                status=u.status.value,
                depth=depths[cid],
                reward_balance=float(u.reward_balance),
            )

        edges.append(
            GraphEdge(
                source=aid,
                target=cid,
                referral_id=str(rec.referral_id),
                is_primary=bool(rec.is_primary),
                created_at=str(rec.created_at),
            )
        )

    return UserGraphResponse(
        root_user=root_node,
        nodes=list(nodes_map.values()),
        edges=edges,
        total_nodes=len(nodes_map),
        max_depth=depth,
    )


@router.get("/{user_id}/rewards", response_model=UserRewardsResponse)
async def get_user_rewards(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Return the last 50 reward transactions for the given user."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    txns = await db.scalars(
        select(RewardTransaction)
        .where(RewardTransaction.user_id == user_id)
        .order_by(RewardTransaction.created_at.desc())
        .limit(50)
    )
    return UserRewardsResponse(
        user_id=user_id,
        total_balance=user.reward_balance,
        transactions=[
            {
                "tx_id": str(t.tx_id),
                "amount": float(t.amount),
                "depth_level": t.depth_level,
                "reward_type": t.reward_type,
                "referral_id": str(t.referral_id),
                "created_at": t.created_at.isoformat(),
            }
            for t in txns
        ],
    )
