"""
Service managing the Claim submission and Administrative Verification workflow.
"""

import secrets
from datetime import datetime, timedelta, timezone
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
        """Approve or reject a claim. Enforced for ADMINISTRATOR, GLOBAL_ADMIN, and INSTITUTION_ADMIN."""
        allowed_admin_roles = (
            UserRole.ADMINISTRATOR,
            UserRole.GLOBAL_ADMIN,
            UserRole.INSTITUTION_ADMIN,
        )
        if admin_user.role not in allowed_admin_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only authorized Administrators can approve or reject claims.",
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

        # If claim approved, generate secure pickup OTP and update report status
        if decision.status == ClaimStatus.APPROVED:
            otp_code = str(secrets.randbelow(900000) + 100000)
            update_data["pickup_otp_code"] = otp_code
            update_data["pickup_otp_expires_at"] = (now + timedelta(days=7)).isoformat()
            self.report_repo.update(claim.report_id, {"status": ItemStatus.CLAIMED.value})

        updated = self.claim_repo.update(claim_id, update_data)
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
