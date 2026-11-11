"""
Pydantic schemas for the Potential Matching Engine and Match Feedback.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import FeedbackRating
from app.schemas.report import ReportResponse


class MatchBreakdown(BaseModel):
    """Detailed score breakdown across weighted dimensions."""

    category: float = Field(..., description="Category score (max 30.0)")
    text_similarity: float = Field(..., description="Item name & description score (max 30.0)")
    location: float = Field(..., description="Location proximity score (max 20.0)")
    date_proximity: float = Field(..., description="Date proximity score (max 15.0)")
    color_and_brand: float = Field(..., description="Colour and brand attribute score (max 5.0)")


class PotentialMatchResponse(BaseModel):
    """A matched report item with weighted score and explanation."""

    report: ReportResponse
    match_score: float = Field(..., ge=0, le=100, description="Overall match score from 0 to 100")
    breakdown: MatchBreakdown
    explanations: list[str] = Field(default_factory=list, description="Human-readable reasons for this match")

    model_config = ConfigDict(from_attributes=True)


class MatchListResponse(BaseModel):
    """List of potential matches for a given report."""

    target_report_id: UUID
    matches: list[PotentialMatchResponse]
    total_candidates_analyzed: int


class MatchFeedbackCreate(BaseModel):
    """Payload to submit user feedback on match relevance."""

    lost_report_id: UUID
    found_report_id: UUID
    rating: FeedbackRating
    match_score: float = Field(..., ge=0, le=100)
    comments: Optional[str] = Field(None, max_length=500)


class MatchFeedbackResponse(BaseModel):
    """Feedback record response."""

    id: UUID
    lost_report_id: UUID
    found_report_id: UUID
    user_id: UUID
    rating: FeedbackRating
    match_score: float
    comments: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
