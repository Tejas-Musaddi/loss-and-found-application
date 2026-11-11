"""
Repository for claims database operations on public.claims.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import Claim


class ClaimRepository:
    """Handles claim database queries."""

    def __init__(self):
        self._table = "claims"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create(self, claim_data: dict[str, Any]) -> Claim:
        """Submit a new claim."""
        clean_data = {}
        for k, v in claim_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            else:
                clean_data[k] = v

        res = self.client.table(self._table).insert(clean_data).execute()
        return Claim.model_validate(res.data[0])

    def get_by_id(self, claim_id: UUID | str) -> Optional[Claim]:
        """Fetch claim by ID."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("id", str(claim_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Claim.model_validate(res.data[0])
        return None

    def list_by_claimant(self, claimant_id: UUID | str) -> list[Claim]:
        """List claims made by a user."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("claimant_id", str(claimant_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [Claim.model_validate(row) for row in (res.data or [])]

    def list_by_report(self, report_id: UUID | str) -> list[Claim]:
        """List claims filed against a specific report."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("report_id", str(report_id))
            .order("created_at", desc=True)
            .execute()
        )
        return [Claim.model_validate(row) for row in (res.data or [])]

    def get_existing_active_claim(
        self, report_id: UUID | str, claimant_id: UUID | str
    ) -> Optional[Claim]:
        """Check if claimant already has an active (non-withdrawn/non-rejected) claim."""
        res = (
            self.client.table(self._table)
            .select("*")
            .eq("report_id", str(report_id))
            .eq("claimant_id", str(claimant_id))
            .not_.in_("status", ["WITHDRAWN", "REJECTED"])
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Claim.model_validate(res.data[0])
        return None

    def update(self, claim_id: UUID | str, update_data: dict[str, Any]) -> Optional[Claim]:
        """Update claim status or review notes."""
        clean_data = {}
        for k, v in update_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            elif hasattr(v, "isoformat"):
                clean_data[k] = v.isoformat()
            elif hasattr(v, "value"):
                clean_data[k] = v.value
            else:
                clean_data[k] = v

        res = (
            self.client.table(self._table)
            .update(clean_data)
            .eq("id", str(claim_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return Claim.model_validate(res.data[0])
        return None
