from __future__ import annotations

import uuid
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.routers.user import get_user_graph
from app.models.user import UserStatus


@pytest.mark.asyncio
async def test_get_user_graph_builds_forward_edges_and_depths():
    root_id = uuid.uuid4()
    child_id = uuid.uuid4()
    grandchild_id = uuid.uuid4()

    root_user = SimpleNamespace(
        user_id=root_id,
        name="Root User",
        email="root@example.com",
        status=UserStatus.ACTIVE,
        reward_balance=Decimal("20.00"),
    )
    child_user = SimpleNamespace(
        user_id=child_id,
        name="Child User",
        email="child@example.com",
        status=UserStatus.ACTIVE,
        reward_balance=Decimal("10.00"),
    )
    grandchild_user = SimpleNamespace(
        user_id=grandchild_id,
        name="Grandchild User",
        email="grand@example.com",
        status=UserStatus.FLAGGED,
        reward_balance=Decimal("2.00"),
    )

    db = AsyncMock()
    db.get = AsyncMock(return_value=root_user)
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            fetchall=lambda: [
                SimpleNamespace(
                    child_id=child_id,
                    ancestor_id=root_id,
                    referral_id=uuid.uuid4(),
                    is_primary=True,
                    created_at="2026-03-30T00:00:00",
                    hop=1,
                ),
                SimpleNamespace(
                    child_id=grandchild_id,
                    ancestor_id=child_id,
                    referral_id=uuid.uuid4(),
                    is_primary=True,
                    created_at="2026-03-30T00:01:00",
                    hop=2,
                ),
            ]
        )
    )
    db.scalars = AsyncMock(return_value=iter([root_user, child_user, grandchild_user]))

    response = await get_user_graph(root_id, depth=3, db=db)

    assert response.total_nodes == 3
    assert {(edge.source, edge.target) for edge in response.edges} == {
        (str(root_id), str(child_id)),
        (str(child_id), str(grandchild_id)),
    }
    node_depths = {node.user_id: node.depth for node in response.nodes}
    assert node_depths[str(root_id)] == 0
    assert node_depths[str(child_id)] == 1
    assert node_depths[str(grandchild_id)] == 2
