"""
Administrator API routes for governance, role assignment, and metrics.
"""

from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import require_admin
from app.models.tables import Profile
from app.schemas.admin import AdminMetricsResponse, AdminUserResponse, AdminUserRoleUpdate
from app.schemas.report import ReportDetailResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Administration"])
_admin_service = AdminService()


@router.get(
    "/dashboard",
    response_model=AdminMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get campus lost & found metrics",
    description="Returns aggregate counts of reports, pending claims, recoveries, and recovery rates.",
)
async def get_admin_dashboard(
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> AdminMetricsResponse:
    """Retrieve operational metrics."""
    return _admin_service.get_metrics(admin_user)


@router.get(
    "/users",
    response_model=list[AdminUserResponse],
    status_code=status.HTTP_200_OK,
    summary="List community members",
    description="Retrieve members within the campus community for permission management.",
)
async def list_admin_users(
    admin_user: Annotated[Profile, Depends(require_admin)],
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[AdminUserResponse]:
    """List members."""
    return _admin_service.list_users(admin_user, limit=limit, offset=offset)


@router.patch(
    "/users/{id}/role",
    response_model=AdminUserResponse,
    status_code=status.HTTP_200_OK,
    summary="Assign user role or verify status",
    description="Promote/demote user to MEMBER, SECURITY, or ADMINISTRATOR.",
)
async def update_user_role(
    id: UUID,
    update_in: AdminUserRoleUpdate,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> AdminUserResponse:
    """Update user role."""
    return _admin_service.update_user_role(admin_user, id, update_in)


@router.get(
    "/reports",
    response_model=list[ReportDetailResponse],
    status_code=status.HTTP_200_OK,
    summary="List all reports with private details",
    description="View full item catalog with unmasked private details for administrative oversight.",
)
async def list_admin_reports(
    admin_user: Annotated[Profile, Depends(require_admin)],
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[ReportDetailResponse]:
    """List reports for administrative review."""
    return _admin_service.list_all_reports(admin_user, limit=limit, offset=offset)
