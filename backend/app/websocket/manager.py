"""
WebSocket connection manager for the live dashboard feed.

Uses a set-based in-memory store. Dead connections are pruned on each broadcast
to prevent memory leaks in long-running deployments.
"""
from __future__ import annotations

import json
import logging
from typing import Set

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WSManager:
    """Manages active WebSocket connections and broadcasts events."""

    def __init__(self) -> None:
        self.connections: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.connections.add(ws)
        logger.info("WS client connected — total: %d", len(self.connections))

    def disconnect(self, ws: WebSocket) -> None:
        self.connections.discard(ws)
        logger.info("WS client disconnected — total: %d", len(self.connections))

    async def broadcast(self, event: dict) -> None:
        """
        Send JSON event to all connected clients.
        Stale/dead connections are collected and removed after iteration.
        """
        dead: Set[WebSocket] = set()
        for ws in self.connections.copy():
            try:
                await ws.send_text(json.dumps(event, default=str))
            except Exception:
                dead.add(ws)
        self.connections -= dead
        if dead:
            logger.debug("Pruned %d dead WS connections", len(dead))


# Module-level singleton — imported by routers and the WS endpoint
ws_manager = WSManager()
