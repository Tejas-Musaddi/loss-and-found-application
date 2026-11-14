"""
Storage repository for managing memberships, drop points, and partner agreements.
"""

from typing import Any, Optional
from uuid import UUID

from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import ApplicationStatus
from app.models.tables import PartnerAgreement, StorageLocation, StorageMembership


class StorageRepository:
    """Handles data access for storage memberships and storage locations."""

    def __init__(self):
        self._memberships_table = "storage_memberships"
        self._locations_table = "storage_locations"
        self._agreements_table = "partner_agreements"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create_membership(self, data: dict[str, Any]) -> StorageMembership:
        """Create a new storage membership application."""
        clean_data = {k: v for k, v in data.items() if v is not None}
        res = self.client.table(self._memberships_table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return StorageMembership.model_validate(res.data[0])
        raise RuntimeError("Failed to insert storage membership application.")

    def get_membership_by_id(self, membership_id: UUID | str) -> Optional[StorageMembership]:
        """Fetch storage membership by ID."""
        res = (
            self.client.table(self._memberships_table)
            .select("*")
            .eq("id", str(membership_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return StorageMembership.model_validate(res.data[0])
        return None

    def get_membership_by_user_id(self, user_id: UUID | str) -> Optional[StorageMembership]:
        """Fetch the latest storage membership application for a given user."""
        res = (
            self.client.table(self._memberships_table)
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if res.data and len(res.data) > 0:
            return StorageMembership.model_validate(res.data[0])
        return None

    def update_membership(self, membership_id: UUID | str, update_data: dict[str, Any]) -> Optional[StorageMembership]:
        """Update a storage membership record."""
        clean_data = {k: v for k, v in update_data.items() if v is not None}
        res = (
            self.client.table(self._memberships_table)
            .update(clean_data)
            .eq("id", str(membership_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return StorageMembership.model_validate(res.data[0])
        return None

    def list_applications(
        self,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[StorageMembership]:
        """List membership applications with optional status filter."""
        query = self.client.table(self._memberships_table).select("*")
        if status:
            query = query.eq("status", status)
        res = query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
        return [StorageMembership.model_validate(row) for row in (res.data or [])]

    def get_active_agreement(self) -> Optional[PartnerAgreement]:
        """Fetch the active storage partner agreement."""
        res = (
            self.client.table(self._agreements_table)
            .select("*")
            .eq("is_active", True)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if res.data and len(res.data) > 0:
            return PartnerAgreement.model_validate(res.data[0])
        return None

    def create_location(self, location_data: dict[str, Any]) -> StorageLocation:
        """Create a new storage location or approved drop point."""
        clean_data = {k: v for k, v in location_data.items() if v is not None}
        res = self.client.table(self._locations_table).insert(clean_data).execute()
        if res.data and len(res.data) > 0:
            return StorageLocation.model_validate(res.data[0])
        raise RuntimeError("Failed to create storage location.")

    def list_public_drop_points(self, active_only: bool = True) -> list[StorageLocation]:
        """Fetch verified public drop points."""
        query = (
            self.client.table(self._locations_table)
            .select("*")
            .eq("is_public_drop_point", True)
        )
        if active_only:
            query = query.eq("is_active", True)
        res = query.order("name", desc=False).execute()
        return [StorageLocation.model_validate(row) for row in (res.data or [])]

    def get_locations_by_member_id(self, member_id: UUID | str) -> list[StorageLocation]:
        """Fetch locations assigned to a storage member."""
        res = (
            self.client.table(self._locations_table)
            .select("*")
            .eq("primary_member_id", str(member_id))
            .execute()
        )
        return [StorageLocation.model_validate(row) for row in (res.data or [])]
