"""
Profile service containing business logic for profile management.
"""

from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.tables import Profile
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileUpdateRequest


class ProfileService:
    """Business operations for user profiles."""

    def __init__(self, repository: Optional[ProfileRepository] = None):
        self.repo = repository or ProfileRepository()

    def get_profile(self, user_id: UUID | str) -> Profile:
        """Retrieve profile by ID or raise 404."""
        profile = self.repo.get_by_id(user_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile for user '{user_id}' not found.",
            )
        return profile

    def update_profile(
        self, user_id: UUID | str, update_req: ProfileUpdateRequest
    ) -> Profile:
        """Update allowed profile fields for a user."""
        update_dict = update_req.model_dump(exclude_unset=True)
        if not update_dict:
            # Nothing to update, return current profile
            return self.get_profile(user_id)

        # Ensure profile exists first
        self.get_profile(user_id)

        updated = self.repo.update(user_id, update_dict)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update profile record.",
            )
        return updated
