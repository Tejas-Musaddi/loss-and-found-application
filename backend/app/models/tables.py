"""
Database entity models representing Supabase PostgreSQL tables.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import (
    ClaimStatus,
    FeedbackRating,
    ItemStatus,
    NotificationType,
    ReportType,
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


class Profile(BaseModel):
    id: UUID
    community_id: Optional[UUID] = None
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    role: UserRole = UserRole.MEMBER
    student_or_staff_id: Optional[str] = None
    department: Optional[str] = None
    is_verified: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ItemReport(BaseModel):
    id: UUID
    community_id: UUID
    reporter_id: UUID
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
    match_count: int = 0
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
