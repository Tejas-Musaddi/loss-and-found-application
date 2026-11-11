"""
Unit & Integration tests for Lost & Found Reporting APIs (Phase 4).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.enums import ItemStatus, ReportType, UserRole
from app.models.tables import ItemReport, Profile

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
MOCK_USER_ID = uuid4()
OTHER_USER_ID = uuid4()


def create_user_profile(
    user_id: UUID = MOCK_USER_ID,
    role: UserRole = UserRole.MEMBER,
    email: str = "reporter@oakridge.edu",
) -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id,
        community_id=MOCK_COMMUNITY_ID,
        full_name="Alex Reporter",
        email=email,
        phone="+1234567890",
        role=role,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


def create_mock_report(
    report_id: UUID = None,
    reporter_id: UUID = MOCK_USER_ID,
    report_type: ReportType = ReportType.LOST,
    title: str = "Sony WH-1000XM4 Headphones",
    status: ItemStatus = ItemStatus.OPEN,
    private_details: str = "Serial number ending in 9874",
) -> ItemReport:
    now = datetime.now(timezone.utc)
    return ItemReport(
        id=report_id or uuid4(),
        community_id=MOCK_COMMUNITY_ID,
        reporter_id=reporter_id,
        report_type=report_type,
        title=title,
        category="Electronics",
        color="Black",
        brand="Sony",
        description="Left on a desk in the main computer lab.",
        location_name="Computer Science Building",
        location_details="Room 304, Desk 12",
        incident_date=now,
        image_url=None,
        private_details=private_details,
        status=status,
        match_count=0,
        created_at=now,
        updated_at=now,
    )


class TestReportCreation:
    """Tests for POST /api/reports."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.create")
    def test_create_lost_report_success(self, mock_create, mock_get_profile, mock_verify):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        report = create_mock_report()
        mock_create.return_value = report

        payload = {
            "title": "Sony WH-1000XM4 Headphones",
            "report_type": "LOST",
            "category": "Electronics",
            "color": "Black",
            "brand": "Sony",
            "description": "Left on a desk in the main computer lab.",
            "location_name": "Computer Science Building",
            "incident_date": datetime.now(timezone.utc).isoformat(),
            "private_details": "Serial number ending in 9874",
        }

        response = client.post(
            "/api/reports",
            headers={"Authorization": "Bearer valid-token"},
            json=payload,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Sony WH-1000XM4 Headphones"
        assert data["report_type"] == "LOST"
        assert data["private_details"] == "Serial number ending in 9874"

    def test_create_report_unauthenticated_fails(self):
        response = client.post("/api/reports", json={})
        assert response.status_code in (401, 403)


class TestReportRetrievalAndPrivacy:
    """Tests for GET /api/reports and GET /api/reports/{id}."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.list_reports")
    def test_list_reports_masks_private_details(
        self, mock_list, mock_get_profile, mock_verify
    ):
        """Public listing must NEVER include private_details."""
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        r1 = create_mock_report()
        r2 = create_mock_report(report_type=ReportType.FOUND, title="Blue Water Bottle")
        mock_list.return_value = ([r1, r2], 2)

        response = client.get(
            "/api/reports",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

        for item in data["items"]:
            # Ensure private_details is not present in public listing schema
            assert "private_details" not in item

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    def test_get_report_owner_sees_private_details(
        self, mock_get_repo, mock_get_profile, mock_verify
    ):
        """Original reporter CAN see their own private ownership details."""
        profile = create_user_profile(user_id=MOCK_USER_ID)
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        report = create_mock_report(reporter_id=MOCK_USER_ID)
        mock_get_repo.return_value = report

        response = client.get(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["private_details"] == "Serial number ending in 9874"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    def test_get_report_other_member_cannot_see_private_details(
        self, mock_get_repo, mock_get_profile, mock_verify
    ):
        """Another community member CANNOT see private ownership evidence."""
        other_profile = create_user_profile(user_id=OTHER_USER_ID)
        mock_verify.return_value = {"id": str(other_profile.id), "email": other_profile.email}
        mock_get_profile.return_value = other_profile

        # Report owned by MOCK_USER_ID, but requested by OTHER_USER_ID
        report = create_mock_report(reporter_id=MOCK_USER_ID)
        mock_get_repo.return_value = report

        response = client.get(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        # private_details must be masked/omitted
        assert "private_details" not in data

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    def test_get_report_admin_can_see_private_details(
        self, mock_get_repo, mock_get_profile, mock_verify
    ):
        """Administrator CAN view private details for verification purposes."""
        admin_profile = create_user_profile(user_id=OTHER_USER_ID, role=UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin_profile.id), "email": admin_profile.email}
        mock_get_profile.return_value = admin_profile

        report = create_mock_report(reporter_id=MOCK_USER_ID)
        mock_get_repo.return_value = report

        response = client.get(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["private_details"] == "Serial number ending in 9874"


class TestReportUpdatesAndDeletion:
    """Tests for PATCH and DELETE /api/reports/{id}."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    @patch("app.services.report_service.ReportRepository.update")
    def test_patch_report_by_owner_succeeds(
        self, mock_update, mock_get_repo, mock_get_profile, mock_verify
    ):
        profile = create_user_profile(user_id=MOCK_USER_ID)
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        report = create_mock_report(reporter_id=MOCK_USER_ID, status=ItemStatus.OPEN)
        mock_get_repo.return_value = report

        updated = report.model_copy(update={"color": "Silver"})
        mock_update.return_value = updated

        response = client.patch(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
            json={"color": "Silver"},
        )

        assert response.status_code == 200
        assert response.json()["color"] == "Silver"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    def test_patch_report_by_non_owner_forbidden(
        self, mock_get_repo, mock_get_profile, mock_verify
    ):
        other_profile = create_user_profile(user_id=OTHER_USER_ID)
        mock_verify.return_value = {"id": str(other_profile.id), "email": other_profile.email}
        mock_get_profile.return_value = other_profile

        report = create_mock_report(reporter_id=MOCK_USER_ID)
        mock_get_repo.return_value = report

        response = client.patch(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
            json={"color": "Silver"},
        )

        assert response.status_code == 403

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.report_service.ReportRepository.get_by_id")
    @patch("app.services.report_service.ReportRepository.delete")
    def test_delete_report_by_admin_succeeds(
        self, mock_delete, mock_get_repo, mock_get_profile, mock_verify
    ):
        admin = create_user_profile(user_id=OTHER_USER_ID, role=UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin.id), "email": admin.email}
        mock_get_profile.return_value = admin

        report = create_mock_report(reporter_id=MOCK_USER_ID)
        mock_get_repo.return_value = report
        mock_delete.return_value = True

        response = client.delete(
            f"/api/reports/{report.id}",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "success"
