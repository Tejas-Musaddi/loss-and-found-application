"""
Item reporting API routes.
"""

from typing import Annotated, Optional, Union
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_user
from app.models.enums import ItemStatus, ReportType
from app.models.tables import Profile
from app.schemas.report import (
    ReportCreate,
    ReportDetailResponse,
    ReportListResponse,
    ReportResponse,
    ReportUpdate,
)
from app.services.report_service import ReportService

router = APIRouter(tags=["Reports"])
_report_service = ReportService()


@router.post(
    "/reports",
    response_model=ReportDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a lost or found item report",
    description="File a new item report. The authenticated user is recorded as the reporter.",
)
async def create_report(
    report_in: ReportCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ReportDetailResponse:
    """File a lost or found report."""
    return _report_service.create_report(current_user, report_in)


@router.get(
    "/reports",
    response_model=ReportListResponse,
    status_code=status.HTTP_200_OK,
    summary="List and filter item reports",
    description="Browse open lost/found reports in the user's community with optional filtering.",
)
async def list_reports(
    current_user: Annotated[Profile, Depends(get_current_user)],
    report_type: Optional[ReportType] = Query(None, description="Filter by LOST or FOUND"),
    category: Optional[str] = Query(None, description="Filter by category"),
    status: Optional[ItemStatus] = Query(None, description="Filter by status (default OPEN)"),
    q: Optional[str] = Query(None, description="Search keyword in title, description, brand, or location"),
    color: Optional[str] = Query(None, description="Filter by item color"),
    location: Optional[str] = Query(None, description="Filter by location name"),
    start_date: Optional[str] = Query(None, description="Earliest incident date (ISO string)"),
    end_date: Optional[str] = Query(None, description="Latest incident date (ISO string)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> ReportListResponse:
    """List public reports."""
    return _report_service.list_reports(
        current_user=current_user,
        report_type=report_type,
        category=category,
        status_filter=status,
        query=q,
        location=location,
        color=color,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/me/reports",
    response_model=ReportListResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated user's reports",
    description="Retrieve all reports filed by the current user.",
)
async def list_my_reports(
    current_user: Annotated[Profile, Depends(get_current_user)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> ReportListResponse:
    """Retrieve caller's filed reports."""
    return _report_service.list_my_reports(current_user, page=page, page_size=page_size)


@router.get(
    "/reports/{id}",
    response_model=Union[ReportDetailResponse, ReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get item report details",
    description="View report details. Note: private_details is only returned to the owner, Admin, or Security.",
)
async def get_report_by_id(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Union[ReportDetailResponse, ReportResponse]:
    """Retrieve single report by ID."""
    return _report_service.get_report(id, current_user=current_user)


@router.patch(
    "/reports/{id}",
    response_model=ReportDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an existing report",
    description="Update report details. Permitted for the original reporter (while OPEN) or an Administrator.",
)
async def update_report(
    id: UUID,
    update_in: ReportUpdate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ReportDetailResponse:
    """Update report details."""
    return _report_service.update_report(id, current_user, update_in)


@router.delete(
    "/reports/{id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a report",
    description="Delete a report. Permitted for an Administrator or the reporter if no claims exist.",
)
async def delete_report(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> dict:
    """Delete report."""
    return _report_service.delete_report(id, current_user)
