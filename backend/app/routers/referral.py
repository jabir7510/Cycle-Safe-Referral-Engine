"""
Referral router — /referral

POST /referral/claim  — claim a referral by code.
  After processing, broadcasts a WebSocket event to all connected dashboards.
"""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends

from app.dependencies import get_referral_service, get_ws_manager
from app.schemas.referral import ReferralClaimRequest, ReferralClaimResponse
from app.services.referral_service import ReferralService
from app.websocket.manager import WSManager

router = APIRouter(prefix="/referral", tags=["referral"])


@router.post("/claim", response_model=ReferralClaimResponse, status_code=201)
async def claim_referral(
    payload: ReferralClaimRequest,
    bg: BackgroundTasks,
    svc: ReferralService = Depends(get_referral_service),
    ws: WSManager = Depends(get_ws_manager),
):
    """
    Claim a referral using a referrer code.

    Pipeline:
      fraud checks → cycle detection → commit edge → reward propagation

    Returns the outcome for every path (valid / rejected / cycle).
    Broadcasts a WS event to connected dashboard clients after returning.
    """
    result = await svc.claim(payload)

    # Determine WS event type from outcome status
    status_val = result.status.value
    if status_val == "valid":
        event_type = "REFERRAL_VALID"
    elif "cycle" in status_val:
        event_type = "CYCLE_DETECTED"
    else:
        event_type = "FRAUD_FLAGGED"

    # Non-blocking broadcast (does not delay the HTTP response)
    bg.add_task(
        ws.broadcast,
        {
            "type": event_type,
            "data": {
                "referral_id": str(result.referral_id),
                "new_user_id": str(result.new_user_id),
                "referrer_id": str(result.referrer_id),
                "status": status_val,
                "message": result.message,
                "cycle_path": result.cycle_path,
                "processing_ms": result.processing_ms,
            },
        },
    )
    return result
