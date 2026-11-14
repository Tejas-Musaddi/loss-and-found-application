"""
Admin service managing metrics, member permissions, institutional hubs,
and storage membership verification.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.core.supabase_client import get_supabase_admin_client
from app.models.enums import (
    ApplicationStatus,
    ClaimStatus,
    CustodyStatus,
    ItemStatus,
    OrganizationType,
    ReportType,
    StorageType,
    SupportTicketStatus,
    UserRole,
)
from app.models.tables import Institution, Profile, StorageLocation, StorageMembership
from app.repositories.institution_repository import InstitutionRepository
from app.repositories.storage_repository import StorageRepository
from app.schemas.admin import (
    AdminMetricsResponse,
    AdminUserResponse,
    AdminUserRoleUpdate,
    InstitutionCreate,
    InstitutionResponse,
    StorageApplicationReviewRequest,
    StorageLocationCreate,
)
from app.schemas.report import ReportDetailResponse
from app.schemas.storage import StorageMembershipResponse


class AdminService:
    """Operations restricted to platform and institutional Administrators."""

    def __init__(
        self,
        storage_repo: Optional[StorageRepository] = None,
        institution_repo: Optional[InstitutionRepository] = None,
    ):
        self.storage_repo = storage_repo or StorageRepository()
        self.institution_repo = institution_repo or InstitutionRepository()

    @property
    def client(self):
        return get_supabase_admin_client()

    def get_metrics(self, admin_user: Profile) -> AdminMetricsResponse:
        """Compute community lost & found health metrics."""
        comm_id = str(admin_user.community_id) if admin_user.community_id else None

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
        total_storage_members = count_table("profiles", {"role": UserRole.STORAGE_MEMBER.value})
        pending_storage_apps = count_table("storage_memberships", {"status": ApplicationStatus.PENDING.value})
        active_drop_points = count_table("storage_locations", {"is_public_drop_point": True, "is_active": True})
        items_in_custody = count_table("item_custody", {"custody_status": CustodyStatus.IN_CUSTODY.value})
        completed_deposits = count_table("item_custody")
        unresolved_tickets = count_table("support_tickets", {"status": SupportTicketStatus.OPEN.value})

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
            total_storage_members=total_storage_members,
            pending_storage_applications=pending_storage_apps,
            active_drop_points=active_drop_points,
            items_in_custody=items_in_custody,
            completed_deposits=completed_deposits,
            unresolved_tickets=unresolved_tickets,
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
        if update_in.institution_id is not None:
            update_data["institution_id"] = str(update_in.institution_id)
        if update_in.is_active is not None:
            update_data["is_active"] = update_in.is_active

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

    # ── Storage Management ────────────────────────────────────────────────
    def list_storage_applications(
        self, admin_user: Profile, status_filter: Optional[str] = None
    ) -> list[StorageMembershipResponse]:
        """Review pending, approved, or rejected storage membership applications."""
        apps = self.storage_repo.list_applications(status=status_filter)
        return [StorageMembershipResponse.model_validate(a) for a in apps]

    def review_storage_application(
        self,
        admin_user: Profile,
        application_id: UUID,
        review_in: StorageApplicationReviewRequest,
    ) -> StorageMembershipResponse:
        """Review storage membership: Approve, Reject, or Request Info."""
        app = self.storage_repo.get_membership_by_id(application_id)
        if not app:
            raise HTTPException(status_code=404, detail="Storage application not found.")

        now = datetime.now(timezone.utc)
        update_payload = {
            "status": review_in.status.value,
            "admin_feedback": review_in.admin_feedback,
            "reviewed_by": str(admin_user.id),
            "reviewed_at": now.isoformat(),
        }

        updated = self.storage_repo.update_membership(application_id, update_payload)

        # If approved, elevate user permissions & activate safe storage location
        if review_in.status == ApplicationStatus.APPROVED:
            # Update user profile role to STORAGE_MEMBER
            new_role = (
                UserRole.INSTITUTION_ADMIN.value
                if app.organization_type in (OrganizationType.COLLEGE, OrganizationType.SCHOOL, OrganizationType.UNIVERSITY)
                else UserRole.STORAGE_MEMBER.value
            )
            self.client.table("profiles").update({"role": new_role}).eq("id", str(app.user_id)).execute()

            # Provision verified storage drop point
            loc_name = (
                review_in.assigned_location_name
                or app.organization_name
                or "Verified Community Safe Drop Point"
            )
            location_payload = {
                "name": loc_name,
                "institution_id": str(app.institution_id) if app.institution_id else None,
                "primary_member_id": str(app.user_id),
                "location_type": app.membership_type.value,
                "address": app.safe_dropoff_address,
                "latitude": app.latitude,
                "longitude": app.longitude,
                "operating_hours": app.operating_hours,
                "max_capacity": app.storage_capacity,
                "current_inventory_count": 0,
                "is_public_drop_point": review_in.is_public_drop_point,
                "is_active": True,
                "contact_phone": app.official_phone,
            }
            try:
                self.storage_repo.create_location(location_payload)
            except Exception:
                pass

        return StorageMembershipResponse.model_validate(updated)

    # ── Institution Management ───────────────────────────────────────────
    def create_institution(
        self, admin_user: Profile, inst_in: InstitutionCreate
    ) -> InstitutionResponse:
        """Register a new campus, school, or university institution."""
        data = inst_in.model_dump()
        data["community_id"] = str(admin_user.community_id) if admin_user.community_id else None
        created = self.institution_repo.create(data)
        return InstitutionResponse.model_validate(created)

    def list_institutions(self, admin_user: Profile) -> list[InstitutionResponse]:
        """List registered educational institutions."""
        institutions = self.institution_repo.list_all(active_only=False)
        return [InstitutionResponse.model_validate(i) for i in institutions]

    # ── Drop Points / Locations ───────────────────────────────────────────
    def list_all_locations(self, admin_user: Profile) -> list[StorageLocation]:
        """List all storage points (both campus desks and public drop points)."""
        res = self.client.table("storage_locations").select("*").order("created_at", desc=True).execute()
        return [StorageLocation.model_validate(r) for r in (res.data or [])]

    def create_location(
        self, admin_user: Profile, loc_in: StorageLocationCreate
    ) -> StorageLocation:
        """Manually provision a storage location or drop point."""
        data = loc_in.model_dump()
        return self.storage_repo.create_location(data)

    def toggle_location_status(
        self, admin_user: Profile, location_id: UUID, is_active: bool
    ) -> StorageLocation:
        """Activate or deactivate a drop point."""
        res = (
            self.client.table("storage_locations")
            .update({"is_active": is_active})
            .eq("id", str(location_id))
            .execute()
        )
        if not res.data or len(res.data) == 0:
            raise HTTPException(status_code=404, detail="Location not found.")
        return StorageLocation.model_validate(res.data[0])
