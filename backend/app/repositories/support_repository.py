"""
Support repository for user complaints, storage disputes, and administrative tickets.
"""

from typing import Any, Optional
from uuid import UUID

from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import SupportTicketStatus
from app.models.tables import SupportTicket


class SupportRepository:
    """Data access for support tickets."""

    def __init__(self):
        self._table = "support_tickets"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create(self, data: dict[str, Any]) -> SupportTicket:
        clean_data = {}
        for k, v in data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif v is not None:
                clean_data[k] = v

        res = self.client.table(self._table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return SupportTicket.model_validate(res.data[0])
        raise RuntimeError("Failed to create support ticket.")

    def get_by_id(self, ticket_id: UUID | str) -> Optional[SupportTicket]:
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(ticket_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return SupportTicket.model_validate(res.data[0])
        return None

    def list_by_user(self, user_id: UUID | str) -> list[SupportTicket]:
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [SupportTicket.model_validate(r) for r in (res.data or [])]

    def list_all(
        self,
        status: Optional[SupportTicketStatus] = None,
        institution_id: Optional[UUID | str] = None,
    ) -> list[SupportTicket]:
        query = self.client.table(self._table).select("*")
        if status:
            query = query.eq("status", status.value)
        if institution_id:
            query = query.eq("institution_id", str(institution_id))
        res = query.order("created_at", desc=True).execute()
        return [SupportTicket.model_validate(r) for r in (res.data or [])]

    def update(self, ticket_id: UUID | str, updates: dict[str, Any]) -> SupportTicket:
        clean_data = {}
        for k, v in updates.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif v is not None:
                clean_data[k] = v

        res = (
            self.client.table(self._table)
            .update(clean_data)
            .eq("id", str(ticket_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return SupportTicket.model_validate(res.data[0])
        raise RuntimeError(f"Failed to update support ticket {ticket_id}")
