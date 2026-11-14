"""
Support service for ticket submission, admin assignment, and issue resolution.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import SupportTicketStatus, UserRole
from app.models.tables import Profile, SupportTicket
from app.repositories.support_repository import SupportRepository
from app.schemas.support import SupportTicketCreate, SupportTicketResponse, SupportTicketUpdate


class SupportService:
    """Business logic for Support Centre."""

    def __init__(self, repo: Optional[SupportRepository] = None):
        self.repo = repo or SupportRepository()

    def create_ticket(self, current_user: Profile, req: SupportTicketCreate) -> SupportTicketResponse:
        data = req.model_dump()
        data["user_id"] = current_user.id
        data["status"] = SupportTicketStatus.OPEN.value
        created = self.repo.create(data)
        return SupportTicketResponse.model_validate(created)

    def get_my_tickets(self, current_user: Profile) -> list[SupportTicketResponse]:
        tickets = self.repo.list_by_user(current_user.id)
        return [SupportTicketResponse.model_validate(t) for t in tickets]

    def list_tickets_for_admin(
        self,
        admin_user: Profile,
        status_filter: Optional[SupportTicketStatus] = None,
        institution_id: Optional[UUID] = None,
    ) -> list[SupportTicketResponse]:
        # Institutional admin can only see their institution tickets
        if admin_user.role == UserRole.INSTITUTION_ADMIN:
            inst_id = admin_user.institution_id or institution_id
            tickets = self.repo.list_all(status=status_filter, institution_id=inst_id)
        else:
            tickets = self.repo.list_all(status=status_filter, institution_id=institution_id)
        return [SupportTicketResponse.model_validate(t) for t in tickets]

    def update_ticket(
        self,
        admin_user: Profile,
        ticket_id: UUID,
        update_in: SupportTicketUpdate,
    ) -> SupportTicketResponse:
        ticket = self.repo.get_by_id(ticket_id)
        if not ticket:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")

        # Institutional scope check
        if admin_user.role == UserRole.INSTITUTION_ADMIN:
            if ticket.institution_id and admin_user.institution_id != ticket.institution_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Institutional administrators cannot manage tickets from other institutions.",
                )

        updates = update_in.model_dump(exclude_unset=True)
        if update_in.status == SupportTicketStatus.RESOLVED and not ticket.resolved_at:
            updates["resolved_at"] = datetime.now(timezone.utc)

        updated = self.repo.update(ticket_id, updates)
        return SupportTicketResponse.model_validate(updated)
