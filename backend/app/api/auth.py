"""
Authentication and Profile management routes.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, status

from app.core.security import get_current_user
from app.models.tables import Profile
from app.schemas.profile import ProfileResponse, ProfileUpdateRequest
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])
_profile_service = ProfileService()


@router.get(
    "/me",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Returns the verified profile and role of the currently authenticated user.",
)
async def get_my_profile(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ProfileResponse:
    """Retrieve the caller's profile."""
    return ProfileResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Updates allowed profile fields (phone, avatar_url, student/staff ID, department).",
)
async def update_my_profile(
    update_data: ProfileUpdateRequest,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ProfileResponse:
    """Update caller's personal profile information."""
    updated = _profile_service.update_profile(current_user.id, update_data)
    return ProfileResponse.model_validate(updated)
