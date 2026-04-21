"""Schemas package."""
from app.schemas.user import UserCreate, UserOut, GraphNode, GraphEdge, UserGraphResponse, UserRewardsResponse
from app.schemas.referral import ReferralClaimRequest, ReferralClaimResponse, ReferralOut
from app.schemas.dashboard import MetricsResponse, TopReferrer, FraudFlagOut

__all__ = [
    "UserCreate", "UserOut", "GraphNode", "GraphEdge", "UserGraphResponse", "UserRewardsResponse",
    "ReferralClaimRequest", "ReferralClaimResponse", "ReferralOut",
    "MetricsResponse", "TopReferrer", "FraudFlagOut",
]
