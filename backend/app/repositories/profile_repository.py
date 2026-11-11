"""
Profile repository for database operations on public.profiles.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import Profile


class ProfileRepository:
    """Handles data access for user profiles."""

    def __init__(self):
        self._table = "profiles"

    @property
    def client(self):
        return get_supabase_admin_client()

    def get_by_id(self, user_id: UUID | str) -> Optional[Profile]:
        """Fetch a profile by user UUID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(user_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Profile.model_validate(res.data[0])
        return None

    def get_by_email(self, email: str) -> Optional[Profile]:
        """Fetch a profile by user email."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("email", email)
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Profile.model_validate(res.data[0])
        return None

    def create(self, profile_data: dict[str, Any]) -> Profile:
        """Create a new profile record."""
        res = (
            self.client.table(self._table)
            .insert(profile_data)
            .execute()
        )
        return Profile.model_validate(res.data[0])

    def update(self, user_id: UUID | str, update_data: dict[str, Any]) -> Optional[Profile]:
        """Update an existing profile record."""
        # Convert UUID fields to string if present
        clean_data = {}
        for k, v in update_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            else:
                clean_data[k] = v

        res = (
            self.client.table(self._table)
            .update(clean_data)
            .eq("id", str(user_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Profile.model_validate(res.data[0])
        return None
