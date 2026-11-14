"""
Administrator API routes for governance, role assignment, institutional hubs,
storage applications, and metrics.
"""

from typing import Annotated, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import require_admin
from app.models.tables import Profile, StorageLocation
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
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Administration"])
_admin_service = AdminService()


@router.get(
    "/dashboard",
    response_model=AdminMetricsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get campus lost & found metrics",
    description="Returns aggregate counts of reports, pending claims, recoveries, recovery rates, and storage drop points.",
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
    description="Promote/demote user to MEMBER, STORAGE_MEMBER, INSTITUTION_ADMIN, SECURITY, or ADMINISTRATOR.",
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


# ── Storage Management Endpoints ───────────────────────────────────────────
@router.get(
    "/storage-applications",
    response_model=list[StorageMembershipResponse],
    status_code=status.HTTP_200_OK,
    summary="List storage membership applications",
)
async def list_storage_applications(
    admin_user: Annotated[Profile, Depends(require_admin)],
    status: Optional[str] = Query(None, description="Filter by PENDING, APPROVED, REJECTED, MORE_INFO_REQUESTED"),
) -> list[StorageMembershipResponse]:
    """Review pending and verified storage applications."""
    return _admin_service.list_storage_applications(admin_user, status_filter=status)


@router.post(
    "/storage-applications/{id}/review",
    response_model=StorageMembershipResponse,
    status_code=status.HTTP_200_OK,
    summary="Review storage membership application",
    description="Approve, reject, or request more information. Approving automatically promotes user to STORAGE_MEMBER.",
)
async def review_storage_application(
    id: UUID,
    review_in: StorageApplicationReviewRequest,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> StorageMembershipResponse:
    """Review and action a storage application."""
    return _admin_service.review_storage_application(admin_user, id, review_in)


# ── Institution Management Endpoints ───────────────────────────────────────
@router.get(
    "/institutions",
    response_model=list[InstitutionResponse],
    status_code=status.HTTP_200_OK,
    summary="List registered educational institutions",
)
async def list_institutions(
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> list[InstitutionResponse]:
    """List colleges, schools, and campuses."""
    return _admin_service.list_institutions(admin_user)


@router.post(
    "/institutions",
    response_model=InstitutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new educational institution / campus hub",
)
async def create_institution(
    inst_in: InstitutionCreate,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> InstitutionResponse:
    """Register school or college campus."""
    return _admin_service.create_institution(admin_user, inst_in)


# ── Storage Locations & Drop Points Endpoints ──────────────────────────────
@router.get(
    "/storage-locations",
    response_model=list[StorageLocation],
    status_code=status.HTTP_200_OK,
    summary="List all storage drop points",
)
async def list_storage_locations(
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> list[StorageLocation]:
    """List storage locations."""
    return _admin_service.list_all_locations(admin_user)


@router.post(
    "/storage-locations",
    response_model=StorageLocation,
    status_code=status.HTTP_201_CREATED,
    summary="Manually provision a storage location",
)
async def create_storage_location(
    loc_in: StorageLocationCreate,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> StorageLocation:
    """Create location."""
    return _admin_service.create_location(admin_user, loc_in)


@router.patch(
    "/storage-locations/{id}/status",
    response_model=StorageLocation,
    status_code=status.HTTP_200_OK,
    summary="Activate or deactivate a drop point",
)
async def toggle_storage_location(
    id: UUID,
    admin_user: Annotated[Profile, Depends(require_admin)],
    is_active: bool = Query(...),
) -> StorageLocation:
    """Toggle location active status."""
    return _admin_service.toggle_location_status(admin_user, id, is_active)
