"""
Weighted matching algorithm for connecting Lost and Found reports.
Implements the 5-attribute scoring model specified in Section 8:
- Category (30%)
- Item name and description (30%)
- Location (20%)
- Date proximity (15%)
- Colour and attributes (5%)
"""

import re
from datetime import datetime
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import FeedbackRating, ItemStatus, ReportType
from app.models.tables import ItemReport, Profile
from app.repositories.feedback_repository import FeedbackRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.match import (
    MatchBreakdown,
    MatchFeedbackCreate,
    MatchFeedbackResponse,
    MatchListResponse,
    PotentialMatchResponse,
)
from app.schemas.report import ReportResponse

STOP_WORDS = {
    "a", "an", "the", "in", "on", "at", "of", "for", "with", "is", "it",
    "and", "or", "to", "my", "i", "was", "near", "found", "lost", "some",
    "by", "from", "left", "inside", "outside", "room", "floor", "desk"
}


def tokenize(text: Optional[str]) -> set[str]:
    """Extract clean normalized word tokens, excluding stop words."""
    if not text:
        return set()
    words = re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())
    return {w for w in words if len(w) > 1 and w not in STOP_WORDS}


def jaccard_similarity(tokens1: set[str], tokens2: set[str]) -> float:
    """Compute Jaccard similarity between two token sets."""
    if not tokens1 or not tokens2:
        return 0.0
    intersection = len(tokens1 & tokens2)
    union = len(tokens1 | tokens2)
    return intersection / union if union > 0 else 0.0


class MatchingEngine:
    """Calculates weighted similarity scores between reports."""

    CATEGORY_WEIGHT = 30.0
    TEXT_WEIGHT = 30.0
    LOCATION_WEIGHT = 20.0
    DATE_WEIGHT = 15.0
    ATTRIBUTE_WEIGHT = 5.0

    @classmethod
    def calculate_match(
        cls, r1: ItemReport, r2: ItemReport
    ) -> tuple[float, MatchBreakdown, list[str]]:
        """Calculate weighted score from 0 to 100 with breakdown and explanations."""
        explanations = []

        # 1. Category (30 pts)
        cat1 = r1.category.strip().lower()
        cat2 = r2.category.strip().lower()
        if cat1 == cat2:
            cat_score = cls.CATEGORY_WEIGHT
            explanations.append(f"Category matches: {r1.category} (+{cat_score:.1f}%)")
        else:
            cat_score = 0.0

        # 2. Text Similarity (30 pts: Title 65%, Description 35%)
        title_sim = jaccard_similarity(tokenize(r1.title), tokenize(r2.title))
        desc_sim = jaccard_similarity(tokenize(r1.description), tokenize(r2.description))
        combined_text_sim = (title_sim * 0.65) + (desc_sim * 0.35)
        text_score = round(combined_text_sim * cls.TEXT_WEIGHT, 2)
        if text_score > 0:
            explanations.append(
                f"Title and description have keyword overlap (+{text_score:.1f}%)"
            )

        # 3. Location (20 pts)
        loc1 = tokenize(f"{r1.location_name} {r1.location_details or ''}")
        loc2 = tokenize(f"{r2.location_name} {r2.location_details or ''}")
        loc_sim = jaccard_similarity(loc1, loc2)

        # Check exact location name match
        if r1.location_name.strip().lower() == r2.location_name.strip().lower():
            loc_score = cls.LOCATION_WEIGHT
            explanations.append(f"Identical location: {r1.location_name} (+{loc_score:.1f}%)")
        elif loc_sim > 0:
            loc_score = round(loc_sim * cls.LOCATION_WEIGHT, 2)
            explanations.append(f"Similar location words match (+{loc_score:.1f}%)")
        else:
            loc_score = 0.0

        # 4. Date Proximity (15 pts)
        # Ensure timezone-aware datetime comparison
        d1 = r1.incident_date.replace(tzinfo=None) if r1.incident_date.tzinfo else r1.incident_date
        d2 = r2.incident_date.replace(tzinfo=None) if r2.incident_date.tzinfo else r2.incident_date
        days_diff = abs((d1 - d2).days)

        if days_diff <= 1:
            date_ratio = 1.0
            date_desc = "within 24 hours"
        elif days_diff <= 3:
            date_ratio = 0.85
            date_desc = f"within {days_diff} days"
        elif days_diff <= 7:
            date_ratio = 0.65
            date_desc = f"within {days_diff} days"
        elif days_diff <= 14:
            date_ratio = 0.40
            date_desc = f"within 2 weeks ({days_diff} days)"
        elif days_diff <= 30:
            date_ratio = 0.15
            date_desc = f"within a month ({days_diff} days)"
        else:
            date_ratio = 0.0
            date_desc = f"{days_diff} days apart"

        date_score = round(date_ratio * cls.DATE_WEIGHT, 2)
        if date_score > 0:
            explanations.append(f"Incident dates are {date_desc} (+{date_score:.1f}%)")

        # 5. Colour & Brand Attributes (5 pts: Colour 3 pts, Brand 2 pts)
        attr_score = 0.0
        if r1.color and r2.color:
            c1 = r1.color.strip().lower()
            c2 = r2.color.strip().lower()
            if c1 == c2 or c1 in c2 or c2 in c1:
                attr_score += 3.0
                explanations.append(f"Matching colour: {r1.color} (+3.0%)")

        if r1.brand and r2.brand:
            b1 = r1.brand.strip().lower()
            b2 = r2.brand.strip().lower()
            if b1 == b2 or b1 in b2 or b2 in b1:
                attr_score += 2.0
                explanations.append(f"Matching brand: {r1.brand} (+2.0%)")

        total_score = round(min(cat_score + text_score + loc_score + date_score + attr_score, 100.0), 1)

        breakdown = MatchBreakdown(
            category=cat_score,
            text_similarity=text_score,
            location=loc_score,
            date_proximity=date_score,
            color_and_brand=attr_score,
        )

        return total_score, breakdown, explanations


class MatchingService:
    """Service orchestrating potential match discovery and user feedback."""

    def __init__(
        self,
        report_repo: Optional[ReportRepository] = None,
        feedback_repo: Optional[FeedbackRepository] = None,
    ):
        self.report_repo = report_repo or ReportRepository()
        self.feedback_repo = feedback_repo or FeedbackRepository()

    def find_potential_matches(
        self,
        report_id: UUID | str,
        current_user: Profile,
        min_score: float = 20.0,
        limit: int = 15,
    ) -> MatchListResponse:
        """Find candidate reports of the opposite type and rank by match score."""
        target = self.report_repo.get_by_id(report_id)
        if not target:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        # Opposite type: if target is LOST, look for FOUND items (and vice versa)
        opposite_type = (
            ReportType.FOUND if target.report_type == ReportType.LOST else ReportType.LOST
        )

        # Fetch active open candidates in the same community
        candidates, total_analyzed = self.report_repo.list_reports(
            community_id=target.community_id,
            report_type=opposite_type,
            status=ItemStatus.OPEN,
            page=1,
            page_size=100,  # Analyze up to 100 candidates
        )

        matches: list[PotentialMatchResponse] = []
        for cand in candidates:
            score, breakdown, explanations = MatchingEngine.calculate_match(target, cand)
            if score >= min_score:
                matches.append(
                    PotentialMatchResponse(
                        report=ReportResponse.model_validate(cand),
                        match_score=score,
                        breakdown=breakdown,
                        explanations=explanations,
                    )
                )

        # Sort matches by score descending
        matches.sort(key=lambda m: m.match_score, reverse=True)
        top_matches = matches[:limit]

        # Update target report's match_count in database
        try:
            self.report_repo.update(target.id, {"match_count": len(matches)})
        except Exception:
            pass

        return MatchListResponse(
            target_report_id=target.id,
            matches=top_matches,
            total_candidates_analyzed=len(candidates),
        )

    def submit_feedback(
        self, current_user: Profile, feedback_in: MatchFeedbackCreate
    ) -> MatchFeedbackResponse:
        """Record user feedback on potential match relevance."""
        feedback_data = feedback_in.model_dump()
        feedback_data["user_id"] = current_user.id

        saved = self.feedback_repo.upsert_feedback(feedback_data)
        return MatchFeedbackResponse.model_validate(saved)
