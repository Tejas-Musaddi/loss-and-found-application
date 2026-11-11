"""
Authentication and Authorization tests (Phase 3).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.core.security import require_admin, require_admin_or_security, require_security
from app.main import app
from app.models.enums import UserRole
from app.models.tables import Profile

client = TestClient(app)

MOCK_USER_ID = uuid4()
MOCK_COMMUNITY_ID = uuid4()


def create_mock_profile(
    user_id: UUID = MOCK_USER_ID,
    role: UserRole = UserRole.MEMBER,
    full_name: str = "Test Member",
    email: str = "member@oakridge.edu",
) -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id,
        community_id=MOCK_COMMUNITY_ID,
        full_name=full_name,
        email=email,
        phone="+1234567890",
        avatar_url=None,
        role=role,
        student_or_staff_id="STU-1001",
        department="Computer Science",
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestAuthenticationEndpoints:
    """Tests for /api/auth/me."""

    def test_get_me_unauthenticated_fails(self):
        """Calling /api/auth/me without an Authorization header should return 401 or 403."""
        response = client.get("/api/auth/me")
        assert response.status_code in (401, 403)

    @patch("app.core.security.verify_supabase_jwt")
    def test_get_me_invalid_token_returns_401(self, mock_verify):
        """When token verification fails, return 401."""
        from fastapi import HTTPException

        mock_verify.side_effect = HTTPException(
            status_code=401, detail="Invalid authentication credentials."
        )

        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer bad-token"},
        )
        assert response.status_code == 401
        assert "Invalid authentication credentials" in response.json()["detail"]

    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.core.security.verify_supabase_jwt")
    def test_get_me_success(self, mock_verify, mock_get_profile):
        """Authenticated user receives their profile."""
        mock_profile = create_mock_profile()
        mock_verify.return_value = {
            "id": str(mock_profile.id),
            "email": mock_profile.email,
            "user_metadata": {"full_name": mock_profile.full_name},
        }
        mock_get_profile.return_value = mock_profile

        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(mock_profile.id)
        assert data["email"] == mock_profile.email
        assert data["role"] == "MEMBER"
        assert data["full_name"] == mock_profile.full_name

    @patch("app.core.security._profile_repo.create")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.core.security.verify_supabase_jwt")
    def test_get_me_auto_provisions_missing_profile(
        self, mock_verify, mock_get_profile, mock_create
    ):
        """If user exists in Supabase Auth but public.profiles row is missing, provision it gracefully."""
        new_id = uuid4()
        mock_verify.return_value = {
            "id": str(new_id),
            "email": "newuser@oakridge.edu",
            "user_metadata": {"full_name": "New User"},
        }
        mock_get_profile.return_value = None  # Not yet in DB

        provisioned_profile = create_mock_profile(
            user_id=new_id,
            email="newuser@oakridge.edu",
            full_name="New User",
        )
        mock_create.return_value = provisioned_profile

        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer valid-token"},
        )

        assert response.status_code == 200
        assert mock_create.called
        assert response.json()["email"] == "newuser@oakridge.edu"

    @patch("app.services.profile_service.ProfileRepository.update")
    @patch("app.services.profile_service.ProfileRepository.get_by_id")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.core.security.verify_supabase_jwt")
    def test_patch_me_updates_allowed_fields(
        self, mock_verify, mock_sec_get, mock_svc_get, mock_update
    ):
        """Users can update their personal contact details and student ID."""
        profile = create_mock_profile()
        mock_verify.return_value = {
            "id": str(profile.id),
            "email": profile.email,
        }
        mock_sec_get.return_value = profile
        mock_svc_get.return_value = profile

        updated_profile = profile.model_copy(
            update={"phone": "+1999888777", "department": "Robotics"}
        )
        mock_update.return_value = updated_profile

        response = client.patch(
            "/api/auth/me",
            headers={"Authorization": "Bearer valid-token"},
            json={"phone": "+1999888777", "department": "Robotics"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["phone"] == "+1999888777"
        assert data["department"] == "Robotics"

    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.core.security.verify_supabase_jwt")
    def test_patch_me_rejects_forbidden_fields(self, mock_verify, mock_get_profile):
        """Users CANNOT change their role or verified status via PATCH /api/auth/me."""
        profile = create_mock_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        response = client.patch(
            "/api/auth/me",
            headers={"Authorization": "Bearer valid-token"},
            json={"role": "ADMINISTRATOR", "is_verified": True},
        )

        # Extra forbidden fields should fail Pydantic schema validation (422)
        assert response.status_code == 422


class TestRoleBasedAccessControl:
    """Test RBAC dependencies."""

    @pytest.mark.anyio
    async def test_require_admin_allows_admin(self):
        admin_profile = create_mock_profile(role=UserRole.ADMINISTRATOR)
        result = await require_admin(admin_profile)
        assert result.role == UserRole.ADMINISTRATOR

    @pytest.mark.anyio
    async def test_require_admin_rejects_member(self):
        from fastapi import HTTPException

        member_profile = create_mock_profile(role=UserRole.MEMBER)
        with pytest.raises(HTTPException) as exc_info:
            await require_admin(member_profile)
        assert exc_info.value.status_code == 403

    @pytest.mark.anyio
    async def test_require_security_allows_security(self):
        security_profile = create_mock_profile(role=UserRole.SECURITY)
        result = await require_security(security_profile)
        assert result.role == UserRole.SECURITY

    @pytest.mark.anyio
    async def test_require_security_rejects_member(self):
        from fastapi import HTTPException

        member_profile = create_mock_profile(role=UserRole.MEMBER)
        with pytest.raises(HTTPException) as exc_info:
            await require_security(member_profile)
        assert exc_info.value.status_code == 403

    @pytest.mark.anyio
    async def test_require_admin_or_security(self):
        from fastapi import HTTPException

        admin_profile = create_mock_profile(role=UserRole.ADMINISTRATOR)
        sec_profile = create_mock_profile(role=UserRole.SECURITY)
        mem_profile = create_mock_profile(role=UserRole.MEMBER)

        assert (await require_admin_or_security(admin_profile)).role == UserRole.ADMINISTRATOR
        assert (await require_admin_or_security(sec_profile)).role == UserRole.SECURITY

        with pytest.raises(HTTPException) as exc_info:
            await require_admin_or_security(mem_profile)
        assert exc_info.value.status_code == 403
