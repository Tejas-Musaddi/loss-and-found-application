"""
Unit & Integration tests for Search and Filtering (Phase 6).
"""

from datetime import datetime, timezone
from unittest.mock import patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.enums import ItemStatus, ReportType, UserRole
from app.models.tables import ItemReport, Profile

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
MOCK_USER_ID = uuid4()


def create_user_profile() -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=MOCK_USER_ID,
        community_id=MOCK_COMMUNITY_ID,
        full_name="Search Tester",
        email="searcher@oakridge.edu",
        role=UserRole.MEMBER,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


def create_sample_reports():
    now = datetime.now(timezone.utc)
    r1 = ItemReport(
        id=uuid4(),
        community_id=MOCK_COMMUNITY_ID,
        reporter_id=MOCK_USER_ID,
        report_type=ReportType.LOST,
        title="Black Leather Fossil Wallet",
        category="Bags & Wallets",
        color="Black",
        brand="Fossil",
        description="Lost somewhere near Campus Library 2nd floor.",
        location_name="Campus Library",
        incident_date=now,
        status=ItemStatus.OPEN,
        created_at=now,
        updated_at=now,
    )
    r2 = ItemReport(
        id=uuid4(),
        community_id=MOCK_COMMUNITY_ID,
        reporter_id=MOCK_USER_ID,
        report_type=ReportType.FOUND,
        title="Dell USB-C 65W Laptop Charger",
        category="Electronics",
        color="Black",
        brand="Dell",
        description="Found plugged into desk at Science Block Room 101.",
        location_name="Science Block",
        incident_date=now,
        status=ItemStatus.OPEN,
        created_at=now,
        updated_at=now,
    )
    r3 = ItemReport(
        id=uuid4(),
        community_id=MOCK_COMMUNITY_ID,
        reporter_id=MOCK_USER_ID,
        report_type=ReportType.FOUND,
        title="Silver Hydro Flask Water Bottle",
        category="Bottles & Tumblers",
        color="Silver",
        brand="Hydro Flask",
        description="Found on bench outside cafeteria.",
        location_name="Cafeteria Quad",
        incident_date=now,
        status=ItemStatus.CLAIMED,
        created_at=now,
        updated_at=now,
    )
    return [r1, r2, r3]


class TestSearchAndFiltering:
    """Tests for advanced filtering on GET /api/reports."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.list_reports")
    def test_search_by_keyword(self, mock_list, mock_get_profile, mock_verify):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        reports = create_sample_reports()
        mock_list.return_value = ([reports[0]], 1)

        response = client.get(
            "/api/reports?q=Wallet",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert "Wallet" in data["items"][0]["title"]
        # Verify repository was called with query="Wallet"
        mock_list.assert_called_once()
        _, kwargs = mock_list.call_args
        assert kwargs["query"] == "Wallet"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.list_reports")
    def test_filter_by_type_and_category(self, mock_list, mock_get_profile, mock_verify):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        reports = create_sample_reports()
        mock_list.return_value = ([reports[1]], 1)

        response = client.get(
            "/api/reports?report_type=FOUND&category=Electronics",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["category"] == "Electronics"
        assert data["items"][0]["report_type"] == "FOUND"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.list_reports")
    def test_filter_by_location_and_color(self, mock_list, mock_get_profile, mock_verify):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        reports = create_sample_reports()
        mock_list.return_value = ([reports[0]], 1)

        response = client.get(
            "/api/reports?location=Library&color=Black",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        _, kwargs = mock_list.call_args
        assert kwargs["location"] == "Library"
        assert kwargs["color"] == "Black"
