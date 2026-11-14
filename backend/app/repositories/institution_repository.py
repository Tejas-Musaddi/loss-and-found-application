"""
Institution repository for managing schools, colleges, and university campuses.
"""

from typing import Any, Optional
from uuid import UUID

from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import Institution


class InstitutionRepository:
    """Data access for educational institutions and campus lost & found hubs."""

    def __init__(self):
        self._table = "institutions"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create(self, data: dict[str, Any]) -> Institution:
        """Create a new institution."""
        clean_data = {k: v for k, v in data.items() if v is not None}
        res = self.client.table(self._table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return Institution.model_validate(res.data[0])
        raise RuntimeError("Failed to create institution record.")

    def get_by_id(self, institution_id: UUID | str) -> Optional[Institution]:
        """Fetch institution by ID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(institution_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Institution.model_validate(res.data[0])
        return None

    def get_by_slug(self, slug: str) -> Optional[Institution]:
        """Fetch institution by unique slug."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("slug", slug)
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Institution.model_validate(res.data[0])
        return None

    def list_all(self, active_only: bool = True) -> list[Institution]:
        """List all registered institutions."""
        query = self.client.table(self._table).select("*")
        if active_only:
            query = query.eq("is_active", True)
        res = query.order("name", desc=False).execute()
        return [Institution.model_validate(row) for row in (res.data or [])]

    def update(self, institution_id: UUID | str, update_data: dict[str, Any]) -> Optional[Institution]:
        """Update an existing institution record."""
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        res = (
            self.client.table(self._table)
            .update(clean_data)
            .eq("id", str(institution_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Institution.model_validate(res.data[0])
        return None
