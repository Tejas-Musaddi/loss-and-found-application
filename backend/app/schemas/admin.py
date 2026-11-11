"""
Pydantic schemas for Administrator and Security Dashboards.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import UserRole


class AdminMetricsResponse(BaseModel):
    """System-wide operational analytics for Administrators."""

    total_reports: int
    open_lost_reports: int
    open_found_reports: int
    pending_claims: int
    approved_claims: int
    total_recoveries: int
    recovery_rate_percent: float
    total_members: int


class AdminUserResponse(BaseModel):
    """User representation for Administrator management."""

    id: UUID
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    role: UserRole
    student_or_staff_id: Optional[str] = None
    department: Optional[str] = None
    is_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminUserRoleUpdate(BaseModel):
    """Payload to assign a role to a user."""

    role: UserRole = Field(..., description="MEMBER, SECURITY, or ADMINISTRATOR")
    is_verified: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")


class SecurityCustodyItem(BaseModel):
    """Item currently in custody or approved for collection."""

    claim_id: UUID
    report_id: UUID
    item_title: str
    category: str
    location_found: str
    finder_name: str
    claimant_id: UUID
    claimant_name: str
    claimant_email: str
    claimant_phone: Optional[str] = None
    approved_at: Optional[datetime] = None
