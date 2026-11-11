"""
Unit & Integration tests for Administrator and Security Dashboards (Phase 10).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.enums import UserRole
from app.models.tables import Profile
from app.schemas.admin import AdminMetricsResponse, AdminUserResponse, SecurityCustodyItem
from app.schemas.report import ReportDetailResponse

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
ADMIN_ID = uuid4()
SECURITY_ID = uuid4()
MEMBER_ID = uuid4()


def create_profile(user_id: UUID, role: UserRole) -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id,
        community_id=MOCK_COMMUNITY_ID,
        full_name=f"User {role.value}",
        email=f"{role.value.lower()}@oakridge.edu",
        role=role,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestAdminDashboardAndEndpoints:
    """Tests for /api/admin endpoints."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.admin_service.AdminService.get_metrics")
    def test_admin_dashboard_metrics(self, mock_metrics, mock_get_profile, mock_verify):
        admin = create_profile(ADMIN_ID, UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin.id), "email": admin.email}
        mock_get_profile.return_value = admin

        mock_metrics.return_value = AdminMetricsResponse(
            total_reports=42,
            open_lost_reports=20,
            open_found_reports=15,
            pending_claims=5,
            approved_claims=2,
            total_recoveries=18,
            recovery_rate_percent=42.9,
            total_members=150,
        )

        response = client.get(
            "/api/admin/dashboard",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total_reports"] == 42
        assert data["recovery_rate_percent"] == 42.9

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    def test_member_forbidden_on_admin_dashboard(self, mock_get_profile, mock_verify):
        member = create_profile(MEMBER_ID, UserRole.MEMBER)
        mock_verify.return_value = {"id": str(member.id), "email": member.email}
        mock_get_profile.return_value = member

        response = client.get(
            "/api/admin/dashboard",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert response.status_code == 403

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.admin_service.AdminService.list_users")
    def test_admin_list_users(self, mock_list_users, mock_get_profile, mock_verify):
        admin = create_profile(ADMIN_ID, UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin.id), "email": admin.email}
        mock_get_profile.return_value = admin

        now = datetime.now(timezone.utc)
        u1 = AdminUserResponse(
            id=MEMBER_ID,
            full_name="Student One",
            email="s1@oakridge.edu",
            role=UserRole.MEMBER,
            is_verified=True,
            created_at=now,
        )
        mock_list_users.return_value = [u1]

        response = client.get(
            "/api/admin/users",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["email"] == "s1@oakridge.edu"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.admin_service.AdminService.update_user_role")
    def test_admin_update_user_role(self, mock_update_role, mock_get_profile, mock_verify):
        admin = create_profile(ADMIN_ID, UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin.id), "email": admin.email}
        mock_get_profile.return_value = admin

        now = datetime.now(timezone.utc)
        promoted = AdminUserResponse(
            id=MEMBER_ID,
            full_name="Student One",
            email="s1@oakridge.edu",
            role=UserRole.SECURITY,
            is_verified=True,
            created_at=now,
        )
        mock_update_role.return_value = promoted

        response = client.patch(
            f"/api/admin/users/{MEMBER_ID}/role",
            headers={"Authorization": "Bearer valid-token"},
            json={"role": "SECURITY", "is_verified": True},
        )

        assert response.status_code == 200
        assert response.json()["role"] == "SECURITY"


class TestSecurityQueueEndpoints:
    """Tests for /api/security endpoints."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.security_service.SecurityService.list_approved_custody_queue")
    def test_security_views_custody_queue(self, mock_queue, mock_get_profile, mock_verify):
        sec = create_profile(SECURITY_ID, UserRole.SECURITY)
        mock_verify.return_value = {"id": str(sec.id), "email": sec.email}
        mock_get_profile.return_value = sec

        item = SecurityCustodyItem(
            claim_id=uuid4(),
            report_id=uuid4(),
            item_title="Silver iPad Pro",
            category="Electronics",
            location_found="Library Desk",
            finder_name="Good Samaritan",
            claimant_id=MEMBER_ID,
            claimant_name="Owner Student",
            claimant_email="owner@oakridge.edu",
        )
        mock_queue.return_value = [item]

        response = client.get(
            "/api/security/custody",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["item_title"] == "Silver iPad Pro"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    def test_member_forbidden_on_security_queue(self, mock_get_profile, mock_verify):
        mem = create_profile(MEMBER_ID, UserRole.MEMBER)
        mock_verify.return_value = {"id": str(mem.id), "email": mem.email}
        mock_get_profile.return_value = mem

        response = client.get(
            "/api/security/custody",
            headers={"Authorization": "Bearer valid-token"},
        )
        assert response.status_code == 403
