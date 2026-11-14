"""
Unit tests for Storage Member Applications and Agreement Workflows (Phase 2).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4
import pytest
from fastapi import HTTPException

from app.models.enums import ApplicationStatus, OrganizationType, StorageType, UserRole
from app.models.tables import Profile, StorageMembership
from app.schemas.storage import StorageMembershipCreate
from app.services.storage_service import StorageService


def create_mock_user(user_id=None, role=UserRole.MEMBER):
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id or uuid4(),
        full_name="Applicant User",
        email="applicant@campus.edu",
        role=role,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestStorageMembershipWorkflow:
    """Tests for Storage Member Application logic."""

    def test_apply_individual_storage_member(self):
        user = create_mock_user()
        mock_storage_repo = MagicMock()
        mock_profile_repo = MagicMock()

        # No existing application
        mock_storage_repo.get_membership_by_user_id.return_value = None

        now = datetime.now(timezone.utc)
        mock_membership = StorageMembership(
            id=uuid4(),
            user_id=user.id,
            membership_type=StorageType.INDIVIDUAL,
            safe_dropoff_address="42 Elm Street, Campus North",
            operating_hours="Mon-Fri 9am-5pm",
            storage_capacity=25,
            emergency_contact="+91-9876543210",
            agreement_accepted=True,
            agreement_version="v1.0",
            status=ApplicationStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        mock_storage_repo.create_membership.return_value = mock_membership

        service = StorageService(storage_repo=mock_storage_repo, profile_repo=mock_profile_repo)

        app_in = StorageMembershipCreate(
            membership_type=StorageType.INDIVIDUAL,
            safe_dropoff_address="42 Elm Street, Campus North",
            operating_hours="Mon-Fri 9am-5pm",
            storage_capacity=25,
            emergency_contact="+91-9876543210",
            agreement_accepted=True,
        )

        res = service.apply_for_membership(user, app_in)

        # Assertions
        assert res.status == ApplicationStatus.PENDING
        assert res.membership_type == StorageType.INDIVIDUAL
        assert res.storage_capacity == 25
        assert res.safe_dropoff_address == "42 Elm Street, Campus North"

        # Assert user role was NOT escalated (profile update only sets storage_membership_id)
        mock_profile_repo.update.assert_called_once_with(
            user.id, {"storage_membership_id": str(mock_membership.id)}
        )

    def test_apply_organization_storage_member(self):
        user = create_mock_user()
        mock_storage_repo = MagicMock()
        mock_profile_repo = MagicMock()

        mock_storage_repo.get_membership_by_user_id.return_value = None

        now = datetime.now(timezone.utc)
        mock_membership = StorageMembership(
            id=uuid4(),
            user_id=user.id,
            membership_type=StorageType.ORGANIZATION,
            organization_type=OrganizationType.COLLEGE,
            organization_name="Apex College of Engineering",
            authorized_representative="Dr. S. Nair",
            official_email="lostandfound@apex.edu",
            official_phone="+91-11-2345-6789",
            safe_dropoff_address="Student Center Room 204",
            operating_hours="Mon-Sat 8am-6pm",
            storage_capacity=100,
            agreement_accepted=True,
            agreement_version="v1.0",
            status=ApplicationStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        mock_storage_repo.create_membership.return_value = mock_membership

        service = StorageService(storage_repo=mock_storage_repo, profile_repo=mock_profile_repo)

        app_in = StorageMembershipCreate(
            membership_type=StorageType.ORGANIZATION,
            organization_type=OrganizationType.COLLEGE,
            organization_name="Apex College of Engineering",
            authorized_representative="Dr. S. Nair",
            official_email="lostandfound@apex.edu",
            official_phone="+91-11-2345-6789",
            safe_dropoff_address="Student Center Room 204",
            operating_hours="Mon-Sat 8am-6pm",
            storage_capacity=100,
            agreement_accepted=True,
        )

        res = service.apply_for_membership(user, app_in)

        assert res.status == ApplicationStatus.PENDING
        assert res.membership_type == StorageType.ORGANIZATION
        assert res.organization_type == OrganizationType.COLLEGE
        assert res.organization_name == "Apex College of Engineering"

    def test_cannot_reapply_if_already_approved(self):
        user = create_mock_user(role=UserRole.STORAGE_MEMBER)
        mock_storage_repo = MagicMock()
        mock_profile_repo = MagicMock()

        now = datetime.now(timezone.utc)
        existing = StorageMembership(
            id=uuid4(),
            user_id=user.id,
            membership_type=StorageType.INDIVIDUAL,
            safe_dropoff_address="Existing Address",
            status=ApplicationStatus.APPROVED,
            created_at=now,
            updated_at=now,
        )
        mock_storage_repo.get_membership_by_user_id.return_value = existing

        service = StorageService(storage_repo=mock_storage_repo, profile_repo=mock_profile_repo)

        app_in = StorageMembershipCreate(
            membership_type=StorageType.INDIVIDUAL,
            safe_dropoff_address="New Address",
            agreement_accepted=True,
        )

        with pytest.raises(HTTPException) as exc:
            service.apply_for_membership(user, app_in)
        assert exc.value.status_code == 400
        assert "already an approved storage member" in exc.value.detail

    def test_partner_agreement_fallback(self):
        mock_storage_repo = MagicMock()
        mock_storage_repo.get_active_agreement.return_value = None

        service = StorageService(storage_repo=mock_storage_repo)
        agreement = service.get_agreement()

        assert agreement.version == "v1.0"
        assert "Storage members agree" in agreement.agreement_text
