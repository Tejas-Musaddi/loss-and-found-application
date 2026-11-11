"""
Admin service managing metrics, member permissions, and audit monitoring.
"""

from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import ClaimStatus, ItemStatus, ReportType, UserRole
from app.models.tables import Profile
from app.schemas.admin import AdminMetricsResponse, AdminUserResponse, AdminUserRoleUpdate
from app.schemas.report import ReportDetailResponse


class AdminService:
    """Operations restricted to platform Administrators."""

    @property
    def client(self):
        return get_supabase_admin_client()

    def get_metrics(self, admin_user: Profile) -> AdminMetricsResponse:
        """Compute community lost & found health metrics."""
        comm_id = str(admin_user.community_id) if admin_user.community_id else None

        # Helper to query counts
        def count_table(table: str, filters: dict = None) -> int:
            builder = self.client.table(table).select("id", count="exact")
            if comm_id and table in ("item_reports", "profiles"):
                builder = builder.eq("community_id", comm_id)
            if filters:
                for k, v in filters.items():
                    builder = builder.eq(k, v)
            res = builder.execute()
            return res.count if res.count is not None else len(res.data or [])

        total_reports = count_table("item_reports")
        open_lost = count_table("item_reports", {"report_type": ReportType.LOST.value, "status": ItemStatus.OPEN.value})
        open_found = count_table("item_reports", {"report_type": ReportType.FOUND.value, "status": ItemStatus.OPEN.value})
        pending_claims = count_table("claims", {"status": ClaimStatus.SUBMITTED.value})
        approved_claims = count_table("claims", {"status": ClaimStatus.APPROVED.value})
        total_recoveries = count_table("recoveries")
        total_members = count_table("profiles")

        recovery_rate = (
            round((total_recoveries / total_reports) * 100, 1) if total_reports > 0 else 0.0
        )

        return AdminMetricsResponse(
            total_reports=total_reports,
            open_lost_reports=open_lost,
            open_found_reports=open_found,
            pending_claims=pending_claims,
            approved_claims=approved_claims,
            total_recoveries=total_recoveries,
            recovery_rate_percent=recovery_rate,
            total_members=total_members,
        )

    def list_users(
        self, admin_user: Profile, limit: int = 50, offset: int = 0
    ) -> list[AdminUserResponse]:
        """List campus profiles for administration."""
        builder = self.client.table("profiles").select("*").order("created_at", desc=True)
        if admin_user.community_id:
            builder = builder.eq("community_id", str(admin_user.community_id))
        res = builder.range(offset, offset + limit - 1).execute()
        return [AdminUserResponse.model_validate(r) for r in (res.data or [])]

    def update_user_role(
        self, admin_user: Profile, target_user_id: UUID | str, update_in: AdminUserRoleUpdate
    ) -> AdminUserResponse:
        """Assign role and verification status to a user."""
        update_data = {"role": update_in.role.value}
        if update_in.is_verified is not None:
            update_data["is_verified"] = update_in.is_verified

        res = (
            self.client.table("profiles")
            .update(update_data)
            .eq("id", str(target_user_id))
            .execute()
        )
        if not res.data or len(res.data) == 0:
            raise HTTPException(status_code=404, detail="User not found.")
        return AdminUserResponse.model_validate(res.data[0])

    def list_all_reports(
        self, admin_user: Profile, limit: int = 50, offset: int = 0
    ) -> list[ReportDetailResponse]:
        """List all reports with full private details for review."""
        builder = self.client.table("item_reports").select("*").order("created_at", desc=True)
        if admin_user.community_id:
            builder = builder.eq("community_id", str(admin_user.community_id))
        res = builder.range(offset, offset + limit - 1).execute()
        return [ReportDetailResponse.model_validate(r) for r in (res.data or [])]
