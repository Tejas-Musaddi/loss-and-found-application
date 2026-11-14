"""
Unit & Integration tests for the Weighted Matching Engine (Phase 7).
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.enums import FeedbackRating, ItemStatus, ReportType, UserRole
from app.models.tables import ItemReport, MatchFeedback, Profile
from app.services.matching_service import MatchingEngine

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
MOCK_USER_ID = uuid4()


def create_user_profile() -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=MOCK_USER_ID,
        community_id=MOCK_COMMUNITY_ID,
        full_name="Match Evaluator",
        email="evaluator@oakridge.edu",
        role=UserRole.MEMBER,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestMatchingAlgorithmWeights:
    """Test the 5-attribute scoring logic in MatchingEngine."""

    def test_exact_match_scores_maximum(self):
        now = datetime.now(timezone.utc)
        r1 = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=MOCK_USER_ID,
            report_type=ReportType.LOST,
            title="Black Lenovo ThinkPad Laptop",
            category="Electronics",
            color="Black",
            brand="Lenovo",
            description="Left in Computer Lab 301 near projector.",
            location_name="Computer Lab 301",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        r2 = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=uuid4(),
            report_type=ReportType.FOUND,
            title="Black Lenovo ThinkPad Laptop",
            category="Electronics",
            color="Black",
            brand="Lenovo",
            description="Found in Computer Lab 301 near projector.",
            location_name="Computer Lab 301",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )

        score, breakdown, explanations = MatchingEngine.calculate_match(r1, r2)
        # Should achieve near 100%
        assert score >= 90.0
        assert breakdown.category == 30.0
        assert breakdown.location == 20.0
        assert breakdown.date_proximity == 15.0
        assert breakdown.color_and_brand == 5.0
        assert len(explanations) >= 4

    def test_disjoint_reports_score_zero(self):
        now = datetime.now(timezone.utc)
        month_ago = now - timedelta(days=60)
        r1 = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=MOCK_USER_ID,
            report_type=ReportType.LOST,
            title="Gold Wedding Ring",
            category="Jewelry & Watches",
            color="Gold",
            brand=None,
            description="Lost in gym locker room.",
            location_name="Campus Gymnasium",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        r2 = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=uuid4(),
            report_type=ReportType.FOUND,
            title="Calculus Textbook Volume 2",
            category="Books & Stationery",
            color="Blue",
            brand=None,
            description="Found outside bus stop bench.",
            location_name="Main Gate Bus Stop",
            incident_date=month_ago,
            status=ItemStatus.OPEN,
            created_at=month_ago,
            updated_at=month_ago,
        )

        score, breakdown, explanations = MatchingEngine.calculate_match(r1, r2)
        assert score == 0.0
        assert breakdown.category == 0.0
        assert breakdown.location == 0.0
        assert breakdown.date_proximity == 0.0

    def test_date_proximity_decay(self):
        now = datetime.now(timezone.utc)
        base = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=MOCK_USER_ID,
            report_type=ReportType.LOST,
            title="Calculator",
            category="Electronics",
            description="TI-84",
            location_name="Room 10",
            incident_date=now,
            created_at=now,
            updated_at=now,
        )

        # 2 days apart -> ~12.75 pts
        cand_2days = base.model_copy(update={"id": uuid4(), "incident_date": now + timedelta(days=2)})
        _, bd_2days, _ = MatchingEngine.calculate_match(base, cand_2days)
        assert bd_2days.date_proximity == 12.75

        # 45 days apart -> 0 pts
        cand_45days = base.model_copy(update={"id": uuid4(), "incident_date": now + timedelta(days=45)})
        _, bd_45days, _ = MatchingEngine.calculate_match(base, cand_45days)
        assert bd_45days.date_proximity == 0.0


class TestMatchingEndpoints:
    """Tests for GET /api/reports/{id}/matches and POST /api/matches/{id}/feedback."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.matching_service.ReportRepository.get_by_id")
    @patch("app.services.matching_service.ReportRepository.list_reports")
    @patch("app.services.matching_service.ReportRepository.update")
    def test_get_matches_returns_ranked_candidates(
        self, mock_update, mock_list, mock_get_repo, mock_get_profile, mock_verify
    ):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        now = datetime.now(timezone.utc)
        target = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=MOCK_USER_ID,
            report_type=ReportType.LOST,
            title="Black Backpack",
            category="Bags & Wallets",
            color="Black",
            description="North Face backpack lost in library.",
            location_name="Library",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        mock_get_repo.return_value = target

        candidate = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=uuid4(),
            report_type=ReportType.FOUND,
            title="Black North Face Backpack",
            category="Bags & Wallets",
            color="Black",
            description="Found in library study lounge.",
            location_name="Library",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        mock_list.return_value = ([candidate], 1)

        response = client.get(
            f"/api/reports/{target.id}/matches",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["target_report_id"] == str(target.id)
        assert len(data["matches"]) == 1
        top_match = data["matches"][0]
        assert top_match["match_score"] >= 70.0
        assert "category" in top_match["breakdown"]
        assert len(top_match["explanations"]) > 0

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.matching_service.FeedbackRepository.upsert_feedback")
    def test_submit_match_feedback_succeeds(
        self, mock_upsert, mock_get_profile, mock_verify
    ):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        lost_id = uuid4()
        found_id = uuid4()
        now = datetime.now(timezone.utc)

        mock_feedback = MatchFeedback(
            id=uuid4(),
            lost_report_id=lost_id,
            found_report_id=found_id,
            user_id=profile.id,
            rating=FeedbackRating.RELEVANT,
            match_score=85.0,
            comments="Very accurate match",
            created_at=now,
        )
        mock_upsert.return_value = mock_feedback

        payload = {
            "lost_report_id": str(lost_id),
            "found_report_id": str(found_id),
            "rating": "RELEVANT",
            "match_score": 85.0,
            "comments": "Very accurate match",
        }

        response = client.post(
            f"/api/matches/{found_id}/feedback",
            headers={"Authorization": "Bearer valid-token"},
            json=payload,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["rating"] == "RELEVANT"
        assert data["match_score"] == 85.0
