"""
Pydantic schemas for Claims and Recovery/Handover workflows.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ClaimStatus


class ClaimCreate(BaseModel):
    """Payload to file an ownership claim on a found item."""

    claim_reason: str = Field(..., min_length=5, max_length=1000, description="Why this item belongs to you")
    proof_description: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Private evidence (identifying features, purchase receipts, lockscreen wallpaper, serial numbers)",
    )
    proof_image_url: Optional[str] = Field(None, max_length=500, description="Optional image URL of receipt/photo")

    model_config = ConfigDict(extra="forbid")


class ClaimResponse(BaseModel):
    """Publicly visible claim summary."""

    id: UUID
    report_id: UUID
    claimant_id: UUID
    claim_reason: str
    status: ClaimStatus
    reviewed_by: Optional[UUID] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ClaimDetailResponse(ClaimResponse):
    """Detailed claim view including confidential proof and pickup OTP verification code.
    Visible only to the claimant and reviewing administrators.
    """

    proof_description: str
    proof_image_url: Optional[str] = None
    pickup_otp_code: Optional[str] = None
    pickup_otp_expires_at: Optional[datetime] = None


class ClaimDecisionRequest(BaseModel):
    """Administrative approval or rejection of a claim."""

    status: ClaimStatus = Field(..., description="APPROVED or REJECTED")
    review_notes: Optional[str] = Field(None, max_length=1000, description="Reason for decision")

    model_config = ConfigDict(extra="forbid")


class HandoverCreate(BaseModel):
    """Campus security handover logging payload."""

    custody_location: str = Field(..., min_length=2, max_length=150, description="Where the item was kept")
    storage_bin_or_shelf: Optional[str] = Field(None, max_length=80, description="Shelf/locker/bin identifier")
    recipient_id: UUID = Field(..., description="UUID of recipient (verified claimant)")
    verification_method: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Method used to verify identity (e.g. Student Photo ID, Driver License)",
    )
    handover_notes: Optional[str] = Field(None, max_length=1000, description="Notes on physical handover")

    model_config = ConfigDict(extra="forbid")


class RecoveryResponse(BaseModel):
    """Handover audit record."""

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
