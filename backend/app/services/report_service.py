"""
Report service containing business logic and privacy rules for item reports.
"""

from typing import Any, Optional, Union
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import ItemStatus, ReportType, UserRole
from app.models.tables import ItemReport, Profile
from app.repositories.report_repository import ReportRepository
from app.schemas.report import (
    ReportCreate,
    ReportDetailResponse,
    ReportListResponse,
    ReportResponse,
    ReportUpdate,
)


class ReportService:
    """Business operations for lost & found reports."""

    def __init__(self, repository: Optional[ReportRepository] = None):
        self.repo = repository or ReportRepository()

    def create_report(
        self, current_user: Profile, report_in: ReportCreate
    ) -> ReportDetailResponse:
        """Create a new lost or found report."""
        community_id = report_in.community_id or current_user.community_id
        if not community_id:
            # Fallback to query first active community if user profile lacks community_id
            from app.core.supabase_client import get_supabase_admin_client

            client = get_supabase_admin_client()
            res = client.table("communities").select("id").eq("is_active", True).limit(1).execute()
            if res.data and len(res.data) > 0:
                community_id = UUID(res.data[0]["id"])
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A valid community_id is required to file a report.",
                )

        report_dict = report_in.model_dump()
        report_dict["reporter_id"] = current_user.id
        report_dict["community_id"] = community_id
        report_dict["status"] = ItemStatus.OPEN.value
        report_dict["match_count"] = 0

        created = self.repo.create(report_dict)

        # Automatically calculate initial potential matches
        try:
            from app.services.matching_service import MatchingService
            matcher = MatchingService(report_repo=self.repo)
            matches_res = matcher.find_potential_matches(created.id, current_user, min_score=15.0)
            created.match_count = len(matches_res.matches)
        except Exception:
            pass

        return ReportDetailResponse.model_validate(created)

    def get_report(
        self, report_id: UUID | str, current_user: Optional[Profile] = None
    ) -> Union[ReportDetailResponse, ReportResponse]:
        """Fetch report by ID, applying privacy masking to private_details."""
        report = self.repo.get_by_id(report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        # Check if caller has permission to view sensitive ownership evidence
        can_view_private = False
        if current_user:
            is_owner = str(current_user.id) == str(report.reporter_id)
            is_staff = current_user.role in (
                UserRole.ADMINISTRATOR,
                UserRole.SECURITY,
                UserRole.GLOBAL_ADMIN,
                UserRole.INSTITUTION_ADMIN,
                UserRole.STORAGE_MEMBER,
            )
            can_view_private = is_owner or is_staff

        if can_view_private:
            return ReportDetailResponse.model_validate(report)
        else:
            return ReportResponse.model_validate(report)

    def list_reports(
        self,
        current_user: Profile,
        report_type: Optional[ReportType] = None,
        category: Optional[str] = None,
        status_filter: Optional[ItemStatus] = None,
        query: Optional[str] = None,
        location: Optional[str] = None,
        color: Optional[str] = None,
        start_date: Optional[Any] = None,
        end_date: Optional[Any] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> ReportListResponse:
        """Browse public reports within caller's community."""
        # By default, filter to user's community
        community_id = current_user.community_id
        items, total = self.repo.list_reports(
            community_id=community_id,
            report_type=report_type,
            category=category,
            status=status_filter,
            query=query,
            location=location,
            color=color,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size,
        )

        has_next = (page * page_size) < total
        return ReportListResponse(
            items=[ReportResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            has_next=has_next,
        )

    def list_my_reports(
        self, current_user: Profile, page: int = 1, page_size: int = 20
    ) -> ReportListResponse:
        """List reports created by the current user."""
        items, total = self.repo.list_by_reporter(
            reporter_id=current_user.id,
            page=page,
            page_size=page_size,
        )
        has_next = (page * page_size) < total
        return ReportListResponse(
            items=[ReportResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            has_next=has_next,
        )

    def update_report(
        self,
        report_id: UUID | str,
        current_user: Profile,
        update_in: ReportUpdate,
    ) -> ReportDetailResponse:
        """Update an existing report."""
        report = self.repo.get_by_id(report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        is_owner = str(current_user.id) == str(report.reporter_id)
        is_admin = current_user.role == UserRole.ADMINISTRATOR

        if not is_admin:
            if not is_owner:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to modify this report.",
                )
            if report.status != ItemStatus.OPEN:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot modify a report that is already claimed or closed.",
                )

        update_dict = update_in.model_dump(exclude_unset=True)
        if not update_dict:
            return ReportDetailResponse.model_validate(report)

        updated = self.repo.update(report_id, update_dict)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update report.",
            )
        return ReportDetailResponse.model_validate(updated)

    def delete_report(self, report_id: UUID | str, current_user: Profile) -> dict:
        """Delete a report."""
        report = self.repo.get_by_id(report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        is_owner = str(current_user.id) == str(report.reporter_id)
        is_admin = current_user.role == UserRole.ADMINISTRATOR

        if not is_admin and not is_owner:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to delete this report.",
            )

        # Check for claims if owner is attempting delete
        if not is_admin and self.repo.has_active_claims(report_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete a report with active claims. Contact administrator.",
            )

        self.repo.delete(report_id)
        return {"status": "success", "message": f"Report '{report_id}' deleted."}
