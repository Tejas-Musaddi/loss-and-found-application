"""
Pydantic schemas for Administrator, Institution, and Storage Management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import (
    ApplicationStatus,
    OrganizationType,
    StorageType,
    UserRole,
)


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
    total_storage_members: int = 0
    pending_storage_applications: int = 0
    active_drop_points: int = 0
    items_in_custody: int = 0
    completed_deposits: int = 0
    unresolved_tickets: int = 0


class AdminUserResponse(BaseModel):
    """User representation for Administrator management."""

    id: UUID
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    role: UserRole
    student_or_staff_id: Optional[str] = None
    department: Optional[str] = None
    institution_id: Optional[UUID] = None
    is_verified: bool
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AdminUserRoleUpdate(BaseModel):
    """Payload to assign a role to a user."""

    role: UserRole = Field(..., description="MEMBER, STORAGE_MEMBER, INSTITUTION_ADMIN, SECURITY, or ADMINISTRATOR")
    institution_id: Optional[UUID] = None
    is_verified: Optional[bool] = None
    is_active: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")


class StorageApplicationReviewRequest(BaseModel):
    """Payload to review and approve/reject/request info on a storage membership."""

    status: ApplicationStatus = Field(..., description="APPROVED, REJECTED, or MORE_INFO_REQUESTED")
    admin_feedback: Optional[str] = None
    is_public_drop_point: bool = Field(False, description="Whether this location accepts public deposits")
    assigned_location_name: Optional[str] = Field(None, description="Custom title for approved drop point")


class InstitutionCreate(BaseModel):
    """Payload to register a school, college, or university campus."""

    name: str = Field(..., min_length=3, max_length=150)
    slug: str = Field(..., min_length=2, max_length=100)
    institution_type: OrganizationType = OrganizationType.COLLEGE
    campus_name: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    designated_department: Optional[str] = None
    responsible_officer_name: Optional[str] = None
    building_and_room: Optional[str] = None
    official_email: Optional[EmailStr] = None
    official_phone: Optional[str] = None
    backup_contact: Optional[str] = None
    operating_hours: Optional[str] = "Monday - Friday, 9:00 AM - 5:00 PM"
    deposit_instructions: Optional[str] = None
    is_active: bool = True


class InstitutionResponse(BaseModel):
    """Representation of an educational institution."""

    id: UUID
    name: str
    slug: str
    institution_type: OrganizationType
    campus_name: Optional[str] = None
    address: Optional[str] = None
    designated_department: Optional[str] = None
    responsible_officer_name: Optional[str] = None
    building_and_room: Optional[str] = None
    official_email: Optional[str] = None
    official_phone: Optional[str] = None
    backup_contact: Optional[str] = None
    operating_hours: Optional[str] = None
    deposit_instructions: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StorageLocationCreate(BaseModel):
    """Payload to create or update an active storage drop point."""

    name: str = Field(..., min_length=3, max_length=150)
    institution_id: Optional[UUID] = None
    primary_member_id: Optional[UUID] = None
    location_type: StorageType = StorageType.INDIVIDUAL
    address: str = Field(..., min_length=5)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    operating_hours: Optional[str] = "Monday - Friday, 9:00 AM - 5:00 PM"
    max_capacity: int = Field(50, ge=1)
    is_public_drop_point: bool = True
    is_active: bool = True
    contact_phone: Optional[str] = None
    instructions: Optional[str] = None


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
