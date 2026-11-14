"""
Storage member API routes for applications, agreements, drop points,
physical custody intake, and item handover confirmations.
"""

from typing import Annotated, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_user, require_storage_member
from app.models.tables import Profile, StorageLocation
from app.schemas.custody import (
    ConfirmPhysicalReceiptRequest,
    CustodyDisputeRequest,
    DepositRequestAction,
    DepositRequestCreate,
    DepositRequestResponse,
    HandoverConfirmRequest,
    ItemCustodyResponse,
    StoragePortalDashboardResponse,
)
from app.schemas.storage import (
    PartnerAgreementResponse,
    StorageMembershipCreate,
    StorageMembershipResponse,
)
from app.services.custody_service import CustodyService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/storage", tags=["Storage & Drop Points"])
_storage_service = StorageService()
_custody_service = CustodyService()


# ── Portal 2: Storage Member Operations ───────────────────────────────────
@router.get(
    "/dashboard",
    response_model=StoragePortalDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Storage Member Portal Dashboard",
    description="Returns assigned locations, pending drop requests, active inventory, and handover queue.",
)
async def get_storage_dashboard(
    current_user: Annotated[Profile, Depends(require_storage_member)],
) -> StoragePortalDashboardResponse:
    """Retrieve Storage Portal dashboard summary."""
    return _custody_service.get_dashboard(current_user)


@router.post(
    "/deposit-requests",
    response_model=DepositRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create item deposit request",
    description="Finder initiates a request to deposit a found item at an approved storage drop point.",
)
async def create_deposit_request(
    req_in: DepositRequestCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> DepositRequestResponse:
    """Create deposit request."""
    return _custody_service.create_deposit_request(current_user, req_in)


@router.post(
    "/deposit-requests/{id}/action",
    response_model=DepositRequestResponse,
    status_code=status.HTTP_200_OK,
    summary="Accept or reject a deposit request",
    description="Storage member accepts or rejects incoming deposit with optional rejection reason.",
)
async def action_deposit_request(
    id: UUID,
    action_in: DepositRequestAction,
    current_user: Annotated[Profile, Depends(require_storage_member)],
) -> DepositRequestResponse:
    """Action deposit request."""
    return _custody_service.action_deposit_request(current_user, id, action_in)


@router.post(
    "/custody/confirm-receipt",
    response_model=ItemCustodyResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Confirm physical receipt of an item",
    description="Log item condition, bin/shelf, and generate digital custody reference.",
)
async def confirm_item_receipt(
    receipt_in: ConfirmPhysicalReceiptRequest,
    current_user: Annotated[Profile, Depends(require_storage_member)],
) -> ItemCustodyResponse:
    """Confirm physical receipt."""
    return _custody_service.confirm_physical_receipt(current_user, receipt_in)


@router.post(
    "/custody/handover-verify",
    status_code=status.HTTP_200_OK,
    summary="Verify and confirm item handover to owner",
    description="Confirm item pickup using OTP or verified ID. Requires an APPROVED claim.",
)
async def confirm_item_handover(
    handover_in: HandoverConfirmRequest,
    current_user: Annotated[Profile, Depends(require_storage_member)],
) -> dict:
    """Confirm physical item handover."""
    return _custody_service.confirm_handover(current_user, handover_in)


@router.post(
    "/custody/report-dispute",
    response_model=ItemCustodyResponse,
    status_code=status.HTTP_200_OK,
    summary="Report damaged, missing, or disputed custody item",
)
async def report_custody_dispute(
    dispute_in: CustodyDisputeRequest,
    current_user: Annotated[Profile, Depends(require_storage_member)],
) -> ItemCustodyResponse:
    """Flag dispute on custody item."""
    return _custody_service.report_dispute(current_user, dispute_in)


# ── Portal 1 & Public: Applications, Agreements & Drop Points ─────────────
@router.post(
    "/apply",
    response_model=StorageMembershipResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Apply for storage membership",
    description="Submit an application to become a verified individual or organization storage member.",
)
async def apply_storage_membership(
    app_in: StorageMembershipCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> StorageMembershipResponse:
    """Submit storage membership application."""
    return _storage_service.apply_for_membership(current_user, app_in)


@router.get(
    "/my-application",
    response_model=Optional[StorageMembershipResponse],
    status_code=status.HTTP_200_OK,
    summary="Get current user's storage application status",
)
async def get_my_storage_application(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> Optional[StorageMembershipResponse]:
    """Retrieve applicant's current status and feedback."""
    return _storage_service.get_my_application(current_user)


@router.get(
    "/agreement",
    response_model=PartnerAgreementResponse,
    status_code=status.HTTP_200_OK,
    summary="Get active storage partner agreement",
)
async def get_storage_partner_agreement() -> PartnerAgreementResponse:
    """Retrieve legal & operational terms for storage members."""
    return _storage_service.get_agreement()


@router.get(
    "/drop-points",
    response_model=list[StorageLocation],
    status_code=status.HTTP_200_OK,
    summary="List verified public drop points",
    description="Returns approved, active public drop-off locations (privacy-safe; excludes individual residences).",
)
async def list_public_drop_points() -> list[StorageLocation]:
    """List approved public drop points."""
    return _storage_service.storage_repo.list_public_drop_points(active_only=True)
