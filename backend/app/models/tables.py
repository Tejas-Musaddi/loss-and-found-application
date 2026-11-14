"""
Database entity models representing Supabase PostgreSQL tables.
Updated for Three-Portal Architecture: Users, Storage Members, Institutional Custody & Public Drop Points.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import (
    ApplicationStatus,
    ClaimStatus,
    CustodyStatus,
    DepositStatus,
    FeedbackRating,
    ItemStatus,
    NotificationType,
    OrganizationType,
    ReportType,
    StorageType,
    SupportTicketStatus,
    TicketPriority,
    UserRole,
)


class Community(BaseModel):
    id: UUID
    name: str
    slug: str
    description: Optional[str] = None
    location: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Institution(BaseModel):
    id: UUID
    community_id: Optional[UUID] = None
    name: str
    slug: str
    institution_type: OrganizationType = OrganizationType.COLLEGE
    campus_name: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    designated_department: Optional[str] = None
    responsible_officer_name: Optional[str] = None
    building_and_room: Optional[str] = None
    official_email: Optional[str] = None
    official_phone: Optional[str] = None
    backup_contact: Optional[str] = None
    operating_hours: Optional[str] = None
    deposit_instructions: Optional[str] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Profile(BaseModel):
    id: UUID
    community_id: Optional[UUID] = None
    institution_id: Optional[UUID] = None
    storage_membership_id: Optional[UUID] = None
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: UserRole = UserRole.MEMBER
    student_or_staff_id: Optional[str] = None
    department: Optional[str] = None
    is_verified: bool = False
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StorageMembership(BaseModel):
    id: UUID
    user_id: UUID
    membership_type: StorageType
    organization_type: Optional[OrganizationType] = None
    organization_name: Optional[str] = None
    authorized_representative: Optional[str] = None
    institution_id: Optional[UUID] = None
    official_email: Optional[str] = None
    official_phone: Optional[str] = None
    id_verification_url: Optional[str] = None
    proof_of_authorization_url: Optional[str] = None
    safe_dropoff_address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    operating_hours: Optional[str] = None
    storage_capacity: int = 20
    emergency_contact: Optional[str] = None
    agreement_accepted: bool = False
    agreement_version: str = "v1.0"
    status: ApplicationStatus = ApplicationStatus.PENDING
    admin_feedback: Optional[str] = None
    reviewed_by: Optional[UUID] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StorageLocation(BaseModel):
    id: UUID
    name: str
    institution_id: Optional[UUID] = None
    primary_member_id: Optional[UUID] = None
    location_type: StorageType = StorageType.INDIVIDUAL
    address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    operating_hours: Optional[str] = None
    max_capacity: int = 50
    current_inventory_count: int = 0
    is_public_drop_point: bool = False
    is_active: bool = True
    contact_phone: Optional[str] = None
    instructions: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PartnerAgreement(BaseModel):
    id: UUID
    title: str
    version: str
    agreement_text: str
    is_active: bool = True
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ItemReport(BaseModel):
    id: UUID
    community_id: UUID
    reporter_id: UUID
    institution_id: Optional[UUID] = None
    storage_location_id: Optional[UUID] = None
    report_type: ReportType
    title: str
    category: str
    color: Optional[str] = None
    brand: Optional[str] = None
    description: str
    location_name: str
    location_details: Optional[str] = None
    incident_date: datetime
    image_url: Optional[str] = None
    private_details: Optional[str] = None
    status: ItemStatus = ItemStatus.OPEN
    deposit_status: DepositStatus = DepositStatus.AWAITING_DEPOSIT
    custody_status: CustodyStatus = CustodyStatus.NOT_IN_CUSTODY
    match_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DepositRequest(BaseModel):
    id: UUID
    report_id: UUID
    depositor_id: UUID
    storage_location_id: UUID
    assigned_member_id: Optional[UUID] = None
    status: DepositStatus = DepositStatus.REQUESTED
    rejection_reason: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ItemCustody(BaseModel):
    id: UUID
    report_id: UUID
    storage_location_id: UUID
    custodian_id: UUID
    custody_reference_code: str
    custody_status: CustodyStatus = CustodyStatus.IN_CUSTODY
    condition_description: Optional[str] = None
    condition_photo_url: Optional[str] = None
    storage_bin_or_shelf: Optional[str] = None
    received_at: datetime
    released_at: Optional[datetime] = None
    dispute_details: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Claim(BaseModel):
    id: UUID
    report_id: UUID
    claimant_id: UUID
    claim_reason: str
    proof_description: str
    proof_image_url: Optional[str] = None
    status: ClaimStatus = ClaimStatus.SUBMITTED
    reviewed_by: Optional[UUID] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    pickup_otp_code: Optional[str] = None
    pickup_otp_expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HandoverRecord(BaseModel):
    id: UUID
    custody_id: UUID
    claim_id: UUID
    recipient_id: UUID
    released_by_id: UUID
    verification_method: str = "OTP_VERIFICATION"
    otp_code_hash: Optional[str] = None
    notes: Optional[str] = None
    completed_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SupportTicket(BaseModel):
    id: UUID
    user_id: UUID
    institution_id: Optional[UUID] = None
    category: str
    subject: str
    description: str
    priority: TicketPriority = TicketPriority.MEDIUM
    status: SupportTicketStatus = SupportTicketStatus.OPEN
    assigned_admin_id: Optional[UUID] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Recovery(BaseModel):
    id: UUID
    claim_id: UUID
    report_id: UUID
    custody_location: str
    storage_bin_or_shelf: Optional[str] = None
    security_officer_id: UUID
    recipient_id: UUID
    verification_method: str
    handover_notes: Optional[str] = None
    handover_completed_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Notification(BaseModel):
    id: UUID
    user_id: UUID
    community_id: UUID
    title: str
    message: str
    type: NotificationType = NotificationType.SYSTEM_ALERT
    reference_id: Optional[UUID] = None
    reference_type: Optional[str] = None
    is_read: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatSession(BaseModel):
    id: UUID
    user_id: UUID
    community_id: UUID
    title: str = "Chat with FindMate"
    context: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessage(BaseModel):
    id: UUID
    session_id: UUID
    sender_role: str
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuditLog(BaseModel):
    id: UUID
    community_id: Optional[UUID] = None
    actor_id: Optional[UUID] = None
    action: str
    target_type: str
    target_id: Optional[UUID] = None
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MatchFeedback(BaseModel):
    id: UUID
    lost_report_id: UUID
    found_report_id: UUID
    user_id: UUID
    rating: FeedbackRating
    match_score: float
    comments: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
