"""
Schemas for Support Centre, user complaints, and storage queries.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import SupportTicketStatus, TicketPriority


class SupportTicketCreate(BaseModel):
    category: str = Field(..., min_length=2, max_length=80, description="Complaint, Query, Dispute, Technical")
    subject: str = Field(..., min_length=5, max_length=200, description="Brief summary of issue")
    description: str = Field(..., min_length=10, max_length=3000, description="Detailed description")
    priority: TicketPriority = Field(default=TicketPriority.MEDIUM)
    institution_id: Optional[UUID] = Field(None, description="Related institution if campus specific")

    model_config = ConfigDict(extra="forbid")


class SupportTicketUpdate(BaseModel):
    assigned_admin_id: Optional[UUID] = None
    priority: Optional[TicketPriority] = None
    status: Optional[SupportTicketStatus] = None
    resolution_notes: Optional[str] = None

    model_config = ConfigDict(extra="forbid")


class SupportTicketResponse(BaseModel):
    id: UUID
    user_id: UUID
    institution_id: Optional[UUID] = None
    category: str
    subject: str
    description: str
    priority: TicketPriority
    status: SupportTicketStatus
    assigned_admin_id: Optional[UUID] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
