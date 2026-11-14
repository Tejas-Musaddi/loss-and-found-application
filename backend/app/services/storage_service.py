"""
Storage service handling membership applications, agreement verification, and drop points.
"""

from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import ApplicationStatus, StorageType, UserRole
from app.models.tables import Profile
from app.repositories.profile_repository import ProfileRepository
from app.repositories.storage_repository import StorageRepository
from app.schemas.storage import (
    PartnerAgreementResponse,
    StorageMembershipCreate,
    StorageMembershipResponse,
)


class StorageService:
    """Business logic for storage membership applications and partner drop points."""

    def __init__(
        self,
        storage_repo: Optional[StorageRepository] = None,
        profile_repo: Optional[ProfileRepository] = None,
    ):
        self.storage_repo = storage_repo or StorageRepository()
        self.profile_repo = profile_repo or ProfileRepository()

    def apply_for_membership(
        self,
        current_user: Profile,
        application_in: StorageMembershipCreate,
    ) -> StorageMembershipResponse:
        """Submit a storage membership application.
        
        Strict Security Guard:
        Submitting an application NEVER elevates user privileges automatically.
        The applicant remains role 'MEMBER' and status 'PENDING' until explicit
        administrator approval.
        """
        # Check if user already has an application
        existing = self.storage_repo.get_membership_by_user_id(current_user.id)
        if existing and existing.status in (ApplicationStatus.PENDING, ApplicationStatus.APPROVED):
            if existing.status == ApplicationStatus.APPROVED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="You are already an approved storage member.",
                )
            # If pending, update the existing application with new details
            update_data = application_in.model_dump()
            update_data["status"] = ApplicationStatus.PENDING.value
            updated = self.storage_repo.update_membership(existing.id, update_data)
            return StorageMembershipResponse.model_validate(updated)

        data = application_in.model_dump()
        data["user_id"] = str(current_user.id)
        data["status"] = ApplicationStatus.PENDING.value

        created = self.storage_repo.create_membership(data)

        # Update user's profile with storage_membership_id pointer (role remains MEMBER)
        try:
            self.profile_repo.update(current_user.id, {"storage_membership_id": str(created.id)})
        except Exception:
            pass

        return StorageMembershipResponse.model_validate(created)

    def get_my_application(self, current_user: Profile) -> Optional[StorageMembershipResponse]:
        """Fetch caller's current storage membership application."""
        app = self.storage_repo.get_membership_by_user_id(current_user.id)
        if not app:
            return None
        return StorageMembershipResponse.model_validate(app)

    def get_agreement(self) -> PartnerAgreementResponse:
        """Fetch the active partner agreement text."""
        agreement = self.storage_repo.get_active_agreement()
        if not agreement:
            from datetime import datetime, timezone
            from uuid import uuid4
            return PartnerAgreementResponse(
                id=uuid4(),
                title="Campus & Community Storage Partner Agreement",
                version="v1.0",
                agreement_text=(
                    "Storage members agree to maintain custody of deposited items securely, "
                    "confirm physical receipts accurately, never claim ownership of stored items, "
                    "report damaged or disputed items immediately, and release items only upon "
                    "verified owner identification and OTP/QR handover confirmation."
                ),
                is_active=True,
                created_at=datetime.now(timezone.utc),
            )
        return PartnerAgreementResponse.model_validate(agreement)
