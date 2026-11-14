"""
Pydantic schemas for Lost & Found item reports.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import CustodyStatus, DepositStatus, ItemStatus, ReportType


class ReportCreate(BaseModel):
    """Payload to submit a lost or found report."""

    title: str = Field(..., min_length=2, max_length=150, description="Item name or title")
    report_type: ReportType = Field(..., description="LOST or FOUND")
    category: str = Field(..., min_length=2, max_length=60, description="Item category")
    color: Optional[str] = Field(None, max_length=50, description="Primary item colour")
    brand: Optional[str] = Field(None, max_length=80, description="Brand or manufacturer (optional)")
    description: str = Field(..., min_length=5, max_length=3000, description="Public item description")
    location_name: str = Field(..., min_length=2, max_length=150, description="Building, room, or general area")
    location_details: Optional[str] = Field(None, max_length=500, description="Specific location notes")
    incident_date: datetime = Field(..., description="When the item was lost or found")
    image_url: Optional[str] = Field(None, max_length=500, description="Optional Supabase Storage image URL")
    private_details: Optional[str] = Field(
        None,
        max_length=1000,
        description="Private identifying details (serial number, wallpaper, hidden marks). Hidden from public view.",
    )
    community_id: Optional[UUID] = Field(
        None,
        description="Target community UUID (defaults to reporter's assigned community)",
    )
    institution_id: Optional[UUID] = Field(
        None,
        description="Optional campus/school institution UUID",
    )
    storage_location_id: Optional[UUID] = Field(
        None,
        description="Optional designated storage location UUID",
    )

    model_config = ConfigDict(extra="forbid")


class ReportUpdate(BaseModel):
    """Payload to update an existing open report."""

    title: Optional[str] = Field(None, min_length=2, max_length=150)
    category: Optional[str] = Field(None, min_length=2, max_length=60)
    color: Optional[str] = Field(None, max_length=50)
    brand: Optional[str] = Field(None, max_length=80)
    description: Optional[str] = Field(None, min_length=5, max_length=3000)
    location_name: Optional[str] = Field(None, min_length=2, max_length=150)
    location_details: Optional[str] = Field(None, max_length=500)
    incident_date: Optional[datetime] = None
    image_url: Optional[str] = Field(None, max_length=500)
    private_details: Optional[str] = Field(None, max_length=1000)
    status: Optional[ItemStatus] = None

    model_config = ConfigDict(extra="forbid")


class ReportResponse(BaseModel):
    """Publicly safe report view. Sensitive private_details are intentionally omitted."""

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
    status: ItemStatus
    deposit_status: DepositStatus = DepositStatus.AWAITING_DEPOSIT
    custody_status: CustodyStatus = CustodyStatus.NOT_IN_CUSTODY
    institution_id: Optional[UUID] = None
    storage_location_id: Optional[UUID] = None
    match_count: int
    created_at: datetime
    updated_at: datetime

    # Reporter public preview (optional join info)
    reporter_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ReportDetailResponse(ReportResponse):
    """Detailed report view with private_details.
    Only provided to the original reporter, Administrators, or Security Personnel.
    """

    private_details: Optional[str] = None


class ReportListResponse(BaseModel):
    """Paginated list of reports."""

    items: list[ReportResponse]
    total: int
    page: int
    page_size: int
    has_next: bool
