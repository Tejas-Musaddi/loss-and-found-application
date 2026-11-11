"""
Service for Security Personnel operations: custody tracking and verification queue.
"""

from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import ClaimStatus
from app.models.tables import Profile
from app.schemas.admin import SecurityCustodyItem


class SecurityService:
    """Security personnel business operations."""

    @property
    def client(self):
        return get_supabase_admin_client()

    def list_approved_custody_queue(self, officer: Profile) -> list[SecurityCustodyItem]:
        """Fetch all approved claims awaiting physical handover."""
        # 1. Fetch claims that are APPROVED
        claims_res = (
            self.client.table("claims")
            .select("id, report_id, claimant_id, reviewed_at")
            .eq("status", ClaimStatus.APPROVED.value)
            .execute()
        )
        claims = claims_res.data or []
        if not claims:
            return []

        # 2. Exclude claims that already have a recovery record
        rec_res = self.client.table("recoveries").select("claim_id").execute()
        completed_claim_ids = {r["claim_id"] for r in (rec_res.data or [])}

        pending_claims = [c for c in claims if c["id"] not in completed_claim_ids]
        if not pending_claims:
            return []

        # 3. Build detailed items list
        items = []
        for c in pending_claims:
            rep_res = self.client.table("item_reports").select("*").eq("id", c["report_id"]).execute()
            claimant_res = self.client.table("profiles").select("*").eq("id", c["claimant_id"]).execute()

            if rep_res.data and claimant_res.data:
                rep = rep_res.data[0]
                cl = claimant_res.data[0]

                # Fetch finder name
                finder_name = "Campus Finder"
                if rep.get("reporter_id"):
                    f_res = self.client.table("profiles").select("full_name").eq("id", rep["reporter_id"]).execute()
                    if f_res.data:
                        finder_name = f_res.data[0].get("full_name", finder_name)

                items.append(
                    SecurityCustodyItem(
                        claim_id=UUID(c["id"]),
                        report_id=UUID(c["report_id"]),
                        item_title=rep.get("title", "Found Item"),
                        category=rep.get("category", "General"),
                        location_found=rep.get("location_name", "Campus"),
                        finder_name=finder_name,
                        claimant_id=UUID(cl["id"]),
                        claimant_name=cl.get("full_name", "Student"),
                        claimant_email=cl.get("email", ""),
                        claimant_phone=cl.get("phone"),
                        approved_at=c.get("reviewed_at"),
                    )
                )

        return items
