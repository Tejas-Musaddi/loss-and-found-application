"""
Repository for physical recovery & handover records on public.recoveries.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import Recovery


class RecoveryRepository:
    """Handles recovery and handover database operations."""

    def __init__(self):
        self._table = "recoveries"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create(self, recovery_data: dict[str, Any]) -> Recovery:
        """Log a new physical handover."""
        clean_data = {}
        for k, v in recovery_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            else:
                clean_data[k] = v

        res = self.client.table(self._table).insert(clean_data).execute()
        return Recovery.model_validate(res.data[0])

    def get_by_id(self, recovery_id: UUID | str) -> Optional[Recovery]:
        """Fetch recovery record by ID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(recovery_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Recovery.model_validate(res.data[0])
        return None

    def get_by_claim_id(self, claim_id: UUID | str) -> Optional[Recovery]:
        """Fetch recovery record by associated claim ID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("claim_id", str(claim_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Recovery.model_validate(res.data[0])
        return None

    def list_all(self, limit: int = 50, offset: int = 0) -> tuple[list[Recovery], int]:
        """List all recovery and handover records for audits."""
        res = (
            self.client.table(self._table)
            .select("*", count="exact")
            .order("handover_completed_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        items = [Recovery.model_validate(row) for row in (res.data or [])]
        total = res.count if res.count is not None else len(items)
        return items, total
