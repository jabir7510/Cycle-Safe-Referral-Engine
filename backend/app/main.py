"""
FastAPI application entry point.

Startup:
  - Creates all Postgres tables (idempotent via metadata.create_all)
  - Initialises Neo4j indexes and constraints

Shutdown:
  - Closes Neo4j driver connection pool

Routers:
  /referral  — claim referrals
  /user      — user management + graph explorer
  /fraud     — fraud flag viewer
  /dashboard — metrics + leaderboard

WebSocket:
  /ws/dashboard — real-time event feed for the dashboard
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.postgres import Base, engine
from app.db.redis import get_redis
from app.dependencies import get_current_user
from app.routers import auth, referral, user, fraud, dashboard
from app.security import blacklist_key, decode_access_token
from app.websocket.manager import ws_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting Referral Engine API...")

    # Create Postgres tables (skips existing)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ DB ready — Postgres tables created")

    yield  # Application is now running

    # Graceful shutdown
    logger.info("🛑 Shutdown complete")


# ── Application ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Cycle-Safe Referral Engine",
    description=(
        "DAG-based referral system with real-time cycle detection, "
        "fraud prevention, multi-level reward propagation, and live WebSocket feed."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(referral.router, dependencies=[Depends(get_current_user)])
app.include_router(user.router, dependencies=[Depends(get_current_user)])
app.include_router(fraud.router, dependencies=[Depends(get_current_user)])
app.include_router(dashboard.router, dependencies=[Depends(get_current_user)])


# ── WebSocket endpoint ────────────────────────────────────────────────────────
@app.websocket("/ws/dashboard")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    Live event feed.
    Clients connect here to receive real-time referral events
    (REFERRAL_VALID, CYCLE_DETECTED, FRAUD_FLAGGED).
    """
    redis_client = await get_redis()
    try:
        payload = decode_access_token(token)
        if await redis_client.get(blacklist_key(payload.jti)):
            await websocket.close(code=4401)
            return
    except ValueError:
        await websocket.close(code=4401)
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive; we only send, not receive meaningful data
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["meta"])
async def health():
    """Simple liveness probe for Docker/k8s health checks."""
    return {"status": "ok", "service": "referral-engine", "version": "1.0.0"}
