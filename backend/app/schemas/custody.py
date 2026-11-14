"""
Pydantic schemas for Physical Custody, Deposit Requests, and Item Handover.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CustodyStatus, DepositStatus
from app.models.tables import StorageLocation
from app.schemas.admin import SecurityCustodyItem


class DepositRequestCreate(BaseModel):
    report_id: UUID
    storage_location_id: UUID


class DepositRequestAction(BaseModel):
    action: str = Field(..., description="'ACCEPT' or 'REJECT'")
    rejection_reason: Optional[str] = None


class DepositRequestResponse(BaseModel):
    id: UUID
    report_id: UUID
    depositor_id: UUID
    storage_location_id: UUID
    assigned_member_id: Optional[UUID] = None
    status: DepositStatus
    rejection_reason: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    item_title: Optional[str] = None
    category: Optional[str] = None
    location_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ConfirmPhysicalReceiptRequest(BaseModel):
    report_id: UUID
    storage_location_id: UUID
    deposit_request_id: Optional[UUID] = None
    condition_description: str = Field(..., min_length=3, max_length=500)
    condition_photo_url: Optional[str] = None
    storage_bin_or_shelf: Optional[str] = Field(None, max_length=80)


class ItemCustodyResponse(BaseModel):
    id: UUID
    report_id: UUID
    storage_location_id: UUID
    custodian_id: UUID
    custody_reference_code: str
    custody_status: CustodyStatus
    condition_description: Optional[str] = None
    condition_photo_url: Optional[str] = None
    storage_bin_or_shelf: Optional[str] = None
    received_at: datetime
    released_at: Optional[datetime] = None
    dispute_details: Optional[str] = None
    item_title: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HandoverConfirmRequest(BaseModel):
    custody_id: UUID
    claim_id: UUID
    verification_method: str = Field("OTP_CODE", description="'OTP_CODE', 'STUDENT_ID_VERIFIED', or 'GOVT_ID'")
    otp_code: Optional[str] = None
    notes: Optional[str] = None


class CustodyDisputeRequest(BaseModel):
    custody_id: UUID
    dispute_details: str = Field(..., min_length=5, max_length=1000)


class StoragePortalDashboardResponse(BaseModel):
    assigned_locations: list[StorageLocation]
    pending_deposit_requests: list[DepositRequestResponse]
    items_in_custody: list[ItemCustodyResponse]
    approved_claims_awaiting_handover: list[SecurityCustodyItem]
    total_capacity: int
    current_occupancy: int
