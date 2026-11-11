"""
Pydantic schemas for User Profile operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import UserRole


class ProfileResponse(BaseModel):
    """Publicly safe user profile representation."""

    id: UUID
    community_id: Optional[UUID] = None
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: UserRole
    student_or_staff_id: Optional[str] = None
    department: Optional[str] = None
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProfileUpdateRequest(BaseModel):
    """Fields a user is allowed to update on their own profile.
    Notice: role, is_verified, id, and email cannot be changed here.
    """

    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    phone: Optional[str] = Field(None, max_length=30)
    avatar_url: Optional[str] = Field(None, max_length=500)
    student_or_staff_id: Optional[str] = Field(None, max_length=60)
    department: Optional[str] = Field(None, max_length=100)
    community_id: Optional[UUID] = None

    model_config = ConfigDict(extra="forbid")
