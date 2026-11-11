"""
Service managing the Claim submission and Administrative Verification workflow.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import ClaimStatus, ItemStatus, ReportType, UserRole
from app.models.tables import Claim, Profile
from app.repositories.claim_repository import ClaimRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.claim import (
    ClaimCreate,
    ClaimDecisionRequest,
    ClaimDetailResponse,
    ClaimResponse,
)


class ClaimService:
    """Business operations for ownership claims."""

    def __init__(
        self,
        claim_repo: Optional[ClaimRepository] = None,
        report_repo: Optional[ReportRepository] = None,
    ):
        self.claim_repo = claim_repo or ClaimRepository()
        self.report_repo = report_repo or ReportRepository()

    def submit_claim(
        self, report_id: UUID | str, current_user: Profile, claim_in: ClaimCreate
    ) -> ClaimDetailResponse:
        """Submit an ownership claim for a found item."""
        report = self.report_repo.get_by_id(report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        if report.report_type != ReportType.FOUND:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Claims can only be filed against FOUND item reports.",
            )

        if report.status in (ItemStatus.CLAIMED, ItemStatus.RECOVERED, ItemStatus.CLOSED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Item is no longer available for claims (current status: {report.status.value}).",
            )

        if str(report.reporter_id) == str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot submit a claim on an item that you reported finding.",
            )

        existing = self.claim_repo.get_existing_active_claim(report_id, current_user.id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an active claim pending for this item.",
            )

        claim_data = claim_in.model_dump()
        claim_data["report_id"] = report.id
        claim_data["claimant_id"] = current_user.id
        claim_data["status"] = ClaimStatus.SUBMITTED.value

        created = self.claim_repo.create(claim_data)
        return ClaimDetailResponse.model_validate(created)

    def list_my_claims(self, current_user: Profile) -> list[ClaimDetailResponse]:
        """List all claims submitted by the caller."""
        claims = self.claim_repo.list_by_claimant(current_user.id)
        return [ClaimDetailResponse.model_validate(c) for c in claims]

    def list_report_claims(
        self, report_id: UUID | str, current_user: Profile
    ) -> list[ClaimResponse]:
        """List claims for an item. Accessible by Admin, Security, or the item reporter."""
        report = self.report_repo.get_by_id(report_id)
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Report '{report_id}' not found.",
            )

        is_owner = str(report.reporter_id) == str(current_user.id)
        is_staff = current_user.role in (UserRole.ADMINISTRATOR, UserRole.SECURITY)

        if not is_owner and not is_staff:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to view claims on this item.",
            )

        claims = self.claim_repo.list_by_report(report_id)
        # If staff, return detail; if reporter, mask proof
        if is_staff:
            return [ClaimDetailResponse.model_validate(c) for c in claims]
        return [ClaimResponse.model_validate(c) for c in claims]

    def decide_claim(
        self,
        claim_id: UUID | str,
        admin_user: Profile,
        decision: ClaimDecisionRequest,
    ) -> ClaimDetailResponse:
        """Approve or reject a claim. Enforced strictly for ADMINISTRATOR role."""
        if admin_user.role != UserRole.ADMINISTRATOR:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Administrators can approve or reject claims.",
            )

        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Claim '{claim_id}' not found.",
            )

        if decision.status not in (ClaimStatus.APPROVED, ClaimStatus.REJECTED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Decision status must be APPROVED or REJECTED.",
            )

        now = datetime.now(timezone.utc)
        update_data = {
            "status": decision.status.value,
            "reviewed_by": admin_user.id,
            "reviewed_at": now.isoformat(),
            "review_notes": decision.review_notes,
        }

        updated = self.claim_repo.update(claim_id, update_data)

        # If claim approved, update the report status to CLAIMED
        if decision.status == ClaimStatus.APPROVED:
            self.report_repo.update(claim.report_id, {"status": ItemStatus.CLAIMED.value})

        return ClaimDetailResponse.model_validate(updated)

    def withdraw_claim(
        self, claim_id: UUID | str, current_user: Profile
    ) -> ClaimDetailResponse:
        """Withdraw an open claim."""
        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Claim '{claim_id}' not found.",
            )

        if str(claim.claimant_id) != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only withdraw your own claims.",
            )

        if claim.status in (ClaimStatus.APPROVED, ClaimStatus.REJECTED, ClaimStatus.WITHDRAWN):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot withdraw claim that is already {claim.status.value}.",
            )

        updated = self.claim_repo.update(claim_id, {"status": ClaimStatus.WITHDRAWN.value})
        return ClaimDetailResponse.model_validate(updated)
