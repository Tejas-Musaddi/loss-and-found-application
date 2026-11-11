"""
Matching engine and feedback API routes.
"""

from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_user
from app.models.tables import Profile
from app.schemas.match import (
    MatchFeedbackCreate,
    MatchFeedbackResponse,
    MatchListResponse,
)
from app.services.matching_service import MatchingService

router = APIRouter(tags=["Matching"])
_matching_service = MatchingService()


@router.get(
    "/reports/{id}/matches",
    response_model=MatchListResponse,
    status_code=status.HTTP_200_OK,
    summary="Find potential matches for a report",
    description="Executes the 5-attribute weighted matching algorithm against opposite-type reports.",
)
async def get_report_matches(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
    min_score: float = Query(20.0, ge=0, le=100, description="Minimum match score threshold (0-100)"),
    limit: int = Query(15, ge=1, le=50, description="Maximum number of matches to return"),
) -> MatchListResponse:
    """Find potential matches ranked by weighted score."""
    return _matching_service.find_potential_matches(
        report_id=id,
        current_user=current_user,
        min_score=min_score,
        limit=limit,
    )


@router.post(
    "/matches/{id}/feedback",
    response_model=MatchFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit feedback on match relevance",
    description="Records user rating (RELEVANT/IRRELEVANT) to evaluate and calibrate matching quality.",
)
async def submit_match_feedback(
    id: UUID,
    feedback_in: MatchFeedbackCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> MatchFeedbackResponse:
    """Submit user feedback for a matched pair."""
    return _matching_service.submit_feedback(current_user, feedback_in)
