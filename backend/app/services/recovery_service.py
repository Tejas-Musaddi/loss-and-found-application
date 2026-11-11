"""
Service managing physical item custody, security verification, and recovery handovers.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import ClaimStatus, ItemStatus, UserRole
from app.models.tables import Profile, Recovery
from app.repositories.claim_repository import ClaimRepository
from app.repositories.recovery_repository import RecoveryRepository
from app.repositories.report_repository import ReportRepository
from app.schemas.claim import HandoverCreate, RecoveryResponse


class RecoveryService:
    """Business operations for physical handovers."""

    def __init__(
        self,
        recovery_repo: Optional[RecoveryRepository] = None,
        claim_repo: Optional[ClaimRepository] = None,
        report_repo: Optional[ReportRepository] = None,
    ):
        self.recovery_repo = recovery_repo or RecoveryRepository()
        self.claim_repo = claim_repo or ClaimRepository()
        self.report_repo = report_repo or ReportRepository()

    def record_handover(
        self,
        claim_id: UUID | str,
        officer: Profile,
        handover_in: HandoverCreate,
    ) -> RecoveryResponse:
        """Record physical handover of an approved item by Security Personnel or Admin."""
        if officer.role not in (UserRole.SECURITY, UserRole.ADMINISTRATOR):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Security Personnel or Administrators can record physical handovers.",
            )

        claim = self.claim_repo.get_by_id(claim_id)
        if not claim:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Claim '{claim_id}' not found.",
            )

        if claim.status != ClaimStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Handover can only be completed for an APPROVED claim.",
            )

        existing_recovery = self.recovery_repo.get_by_claim_id(claim_id)
        if existing_recovery:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A recovery handover record already exists for this claim.",
            )

        now = datetime.now(timezone.utc)
        rec_data = handover_in.model_dump()
        rec_data["claim_id"] = claim.id
        rec_data["report_id"] = claim.report_id
        rec_data["security_officer_id"] = officer.id
        rec_data["handover_completed_at"] = now.isoformat()

        recovery = self.recovery_repo.create(rec_data)

        # Mark report as RECOVERED
        self.report_repo.update(claim.report_id, {"status": ItemStatus.RECOVERED.value})

        return RecoveryResponse.model_validate(recovery)

    def list_recoveries(
        self, officer: Profile, limit: int = 50, offset: int = 0
    ) -> tuple[list[RecoveryResponse], int]:
        """List recovery records for audit. Permitted for Security and Admin."""
        if officer.role not in (UserRole.SECURITY, UserRole.ADMINISTRATOR):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access restricted to Security Personnel and Administrators.",
            )

        items, total = self.recovery_repo.list_all(limit=limit, offset=offset)
        return [RecoveryResponse.model_validate(r) for r in items], total
