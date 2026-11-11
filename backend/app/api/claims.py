"""
Claims management API routes.
"""

from typing import Annotated, Union
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.core.security import get_current_user, require_admin
from app.models.tables import Profile
from app.schemas.claim import (
    ClaimCreate,
    ClaimDecisionRequest,
    ClaimDetailResponse,
    ClaimResponse,
)
from app.services.claim_service import ClaimService

router = APIRouter(tags=["Claims"])
_claim_service = ClaimService()


@router.post(
    "/reports/{id}/claims",
    response_model=ClaimDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit an ownership claim",
    description="File an ownership claim on a found item with private evidence and justification.",
)
async def submit_claim(
    id: UUID,
    claim_in: ClaimCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ClaimDetailResponse:
    """Submit a new claim."""
    return _claim_service.submit_claim(id, current_user, claim_in)


@router.get(
    "/me/claims",
    response_model=list[ClaimDetailResponse],
    status_code=status.HTTP_200_OK,
    summary="List authenticated user's claims",
    description="Retrieve all claims filed by the currently logged-in member.",
)
async def list_my_claims(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> list[ClaimDetailResponse]:
    """List caller's submitted claims."""
    return _claim_service.list_my_claims(current_user)


@router.get(
    "/reports/{id}/claims",
    response_model=list[Union[ClaimDetailResponse, ClaimResponse]],
    status_code=status.HTTP_200_OK,
    summary="List claims for a report",
    description="View claims filed against an item. Allowed for the finder, Administrator, or Security.",
)
async def list_report_claims(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> list[Union[ClaimDetailResponse, ClaimResponse]]:
    """List claims filed for an item."""
    return _claim_service.list_report_claims(id, current_user)


@router.patch(
    "/admin/claims/{id}/decision",
    response_model=ClaimDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Admin decision on claim",
    description="Approve or reject a claim after reviewing ownership proof. Requires Administrator role.",
)
async def decide_claim(
    id: UUID,
    decision: ClaimDecisionRequest,
    admin_user: Annotated[Profile, Depends(require_admin)],
) -> ClaimDetailResponse:
    """Approve or reject claim."""
    return _claim_service.decide_claim(id, admin_user, decision)


@router.post(
    "/claims/{id}/withdraw",
    response_model=ClaimDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Withdraw an open claim",
    description="Withdraw a submitted claim before review is completed.",
)
async def withdraw_claim(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ClaimDetailResponse:
    """Withdraw claim."""
    return _claim_service.withdraw_claim(id, current_user)
