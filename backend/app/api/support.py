"""
Support Centre API routes for filing complaints, queries, and admin resolution.
"""

from typing import Annotated, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_user, require_admin
from app.models.enums import SupportTicketStatus
from app.models.tables import Profile
from app.schemas.support import SupportTicketCreate, SupportTicketResponse, SupportTicketUpdate
from app.services.support_service import SupportService

router = APIRouter(prefix="/support", tags=["Support Centre"])
_support_service = SupportService()


@router.post(
    "/tickets",
    response_model=SupportTicketResponse,
    status_code=status.HTTP_201_CREATED,
    summary="File a support ticket or complaint",
)
async def create_support_ticket(
    ticket_in: SupportTicketCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> SupportTicketResponse:
    """Submit a complaint or query."""
    return _support_service.create_ticket(current_user, ticket_in)


@router.get(
    "/my-tickets",
    response_model=list[SupportTicketResponse],
    status_code=status.HTTP_200_OK,
    summary="List caller's own support tickets",
)
async def list_my_tickets(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> list[SupportTicketResponse]:
    """List tickets filed by current user."""
    return _support_service.get_my_tickets(current_user)


@router.get(
    "/admin/tickets",
    response_model=list[SupportTicketResponse],
    status_code=status.HTTP_200_OK,
    summary="Admin list of support tickets",
)
async def list_admin_tickets(
    admin_user: Annotated[Profile, Depends(require_admin)],
    status: Optional[SupportTicketStatus] = Query(None),
    institution_id: Optional[UUID] = Query(None),
) -> list[SupportTicketResponse]:
    """List tickets for administrative review."""
    return _support_service.list_tickets_for_admin(admin_user, status_filter=status, institution_id=institution_id)


@router.patch(
    "/admin/tickets/{id}",
    response_model=SupportTicketResponse,
    status_code=status.HTTP_200_OK,
    summary="Assign or resolve support ticket",
)
async def update_admin_ticket(
    id: UUID,
    update_in: SupportTicketUpdate,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> SupportTicketResponse:
    """Update ticket assignment or resolution."""
    return _support_service.update_ticket(admin_user, id, update_in)
