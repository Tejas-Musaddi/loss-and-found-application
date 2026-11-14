"""
Pydantic schemas for Storage Memberships and Partner Drop Points.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import (
    ApplicationStatus,
    OrganizationType,
    StorageType,
)


class StorageMembershipCreate(BaseModel):
    membership_type: StorageType
    organization_type: Optional[OrganizationType] = None
    organization_name: Optional[str] = None
    authorized_representative: Optional[str] = None
    institution_id: Optional[UUID] = None
    institution_name: Optional[str] = None
    designated_department: Optional[str] = None
    responsible_officer_name: Optional[str] = None
    building_and_room: Optional[str] = None
    official_email: Optional[EmailStr] = None
    official_phone: Optional[str] = None
    id_verification_url: Optional[str] = None
    proof_of_authorization_url: Optional[str] = None
    safe_dropoff_address: str = Field(..., min_length=5, max_length=500)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    operating_hours: Optional[str] = Field("Monday - Friday, 9:00 AM - 5:00 PM", max_length=150)
    storage_capacity: int = Field(20, ge=1, le=1000)
    emergency_contact: Optional[str] = None
    agreement_accepted: bool = Field(True, description="Must accept partner agreement")
    agreement_version: str = "v1.0"


class StorageMembershipResponse(BaseModel):
    id: UUID
    user_id: UUID
    membership_type: StorageType
    organization_type: Optional[OrganizationType] = None
    organization_name: Optional[str] = None
    authorized_representative: Optional[str] = None
    institution_id: Optional[UUID] = None
    safe_dropoff_address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    operating_hours: Optional[str] = None
    storage_capacity: int
    emergency_contact: Optional[str] = None
    agreement_accepted: bool
    agreement_version: str
    status: ApplicationStatus
    admin_feedback: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StorageMembershipReview(BaseModel):
    status: ApplicationStatus = Field(..., description="APPROVED, REJECTED, or MORE_INFO_REQUESTED")
    admin_feedback: Optional[str] = None
    assign_public_drop_point: bool = False
    assigned_location_name: Optional[str] = None


class PartnerAgreementResponse(BaseModel):
    id: UUID
    title: str
    version: str
    agreement_text: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
