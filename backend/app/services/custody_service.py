"""
Custody service handling physical item intake, condition logging,
deposit requests, dispute reporting, and verified item handovers.
"""

from datetime import datetime, timezone
import secrets
from typing import Optional
from uuid import UUID
from fastapi import HTTPException, status

from app.models.enums import (
    ClaimStatus,
    CustodyStatus,
    DepositStatus,
    ItemStatus,
    UserRole,
)
from app.models.tables import Profile
from app.repositories.claim_repository import ClaimRepository
from app.repositories.custody_repository import CustodyRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.storage_repository import StorageRepository
from app.schemas.admin import SecurityCustodyItem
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


class CustodyService:
    """Operations for Storage Members managing item custody and handovers."""

    def __init__(
        self,
        custody_repo: Optional[CustodyRepository] = None,
        storage_repo: Optional[StorageRepository] = None,
        report_repo: Optional[ReportRepository] = None,
        claim_repo: Optional[ClaimRepository] = None,
    ):
        self.custody_repo = custody_repo or CustodyRepository()
        self.storage_repo = storage_repo or StorageRepository()
        self.report_repo = report_repo or ReportRepository()
        self.claim_repo = claim_repo or ClaimRepository()

    def get_dashboard(self, current_user: Profile) -> StoragePortalDashboardResponse:
        """Dashboard data for Storage Member Portal."""
        # Locations assigned to this member
        locations = self.storage_repo.get_locations_by_member_id(current_user.id)
        if not locations and current_user.role in (UserRole.ADMINISTRATOR, UserRole.GLOBAL_ADMIN):
            locations = self.storage_repo.list_public_drop_points(active_only=False)

        loc_ids = [str(l.id) for l in locations]

        # Gather pending deposit requests
        all_deposits: list[DepositRequestResponse] = []
        for lid in loc_ids:
            reqs = self.custody_repo.list_deposit_requests_by_location(lid, status=DepositStatus.REQUESTED.value)
            for r in reqs:
                rep = self.report_repo.get_by_id(r.report_id)
                all_deposits.append(
                    DepositRequestResponse(
                        id=r.id,
                        report_id=r.report_id,
                        depositor_id=r.depositor_id,
                        storage_location_id=r.storage_location_id,
                        assigned_member_id=r.assigned_member_id,
                        status=r.status,
                        rejection_reason=r.rejection_reason,
                        expires_at=r.expires_at,
                        created_at=r.created_at,
                        updated_at=r.updated_at,
                        item_title=rep.title if rep else "Item Report",
                        category=rep.category if rep else "Other",
                    )
                )

        # Gather items currently in custody
        custody_rows = self.custody_repo.list_custody_by_custodian(current_user.id, status=CustodyStatus.IN_CUSTODY.value)
        custody_items: list[ItemCustodyResponse] = []
        for c in custody_rows:
            rep = self.report_repo.get_by_id(c.report_id)
            custody_items.append(
                ItemCustodyResponse(
                    id=c.id,
                    report_id=c.report_id,
                    storage_location_id=c.storage_location_id,
                    custodian_id=c.custodian_id,
                    custody_reference_code=c.custody_reference_code,
                    custody_status=c.custody_status,
                    condition_description=c.condition_description,
                    condition_photo_url=c.condition_photo_url,
                    storage_bin_or_shelf=c.storage_bin_or_shelf,
                    received_at=c.received_at,
                    released_at=c.released_at,
                    dispute_details=c.dispute_details,
                    item_title=rep.title if rep else "Secured Item",
                    category=rep.category if rep else "General",
                    created_at=c.created_at,
                    updated_at=c.updated_at,
                )
            )

        # Approved claims awaiting handover collection
        approved_claims = self.claim_repo.list_approved_claims_for_handover()
        handover_queue = [
            SecurityCustodyItem(
                claim_id=c.id,
                report_id=c.report_id,
                item_title=getattr(c, "item_title", "Found Property"),
                category=getattr(c, "item_category", "General"),
                location_found=getattr(c, "item_location", "Campus"),
                finder_name="Campus Finder",
                claimant_id=c.claimant_id,
                claimant_name=getattr(c, "claimant_name", "Verified Owner"),
                claimant_email=getattr(c, "claimant_email", "owner@campus.edu"),
                approved_at=c.reviewed_at,
            )
            for c in approved_claims
        ]

        total_cap = sum(l.max_capacity for l in locations) or 50
        occupancy = len(custody_items)

        return StoragePortalDashboardResponse(
            assigned_locations=locations,
            pending_deposit_requests=all_deposits,
            items_in_custody=custody_items,
            approved_claims_awaiting_handover=handover_queue,
            total_capacity=total_cap,
            current_occupancy=occupancy,
        )

    def create_deposit_request(
        self, current_user: Profile, req_in: DepositRequestCreate
    ) -> DepositRequestResponse:
        """Finder creates a request to deposit an item at a verified storage point."""
        rep = self.report_repo.get_by_id(req_in.report_id)
        if not rep:
            raise HTTPException(status_code=404, detail="Item report not found.")

        payload = {
            "report_id": str(req_in.report_id),
            "depositor_id": str(current_user.id),
            "storage_location_id": str(req_in.storage_location_id),
            "status": DepositStatus.REQUESTED.value,
        }
        created = self.custody_repo.create_deposit_request(payload)

        # Update report deposit status
        self.report_repo.update(
            rep.id,
            {
                "deposit_status": DepositStatus.REQUESTED.value,
                "storage_location_id": str(req_in.storage_location_id),
            },
        )

        return DepositRequestResponse.model_validate(created)

    def action_deposit_request(
        self, current_user: Profile, request_id: UUID, action_in: DepositRequestAction
    ) -> DepositRequestResponse:
        """Storage member accepts or rejects a deposit request with reason."""
        req = self.custody_repo.get_deposit_request(request_id)
        if not req:
            raise HTTPException(status_code=404, detail="Deposit request not found.")

        new_status = (
            DepositStatus.ACCEPTED.value
            if action_in.action.upper() == "ACCEPT"
            else DepositStatus.REJECTED.value
        )
        update_data = {
            "status": new_status,
            "assigned_member_id": str(current_user.id),
            "rejection_reason": action_in.rejection_reason,
        }
        updated = self.custody_repo.update_deposit_request(request_id, update_data)

        # Update item report deposit_status
        self.report_repo.update(req.report_id, {"deposit_status": new_status})

        return DepositRequestResponse.model_validate(updated)

    def confirm_physical_receipt(
        self, current_user: Profile, receipt_in: ConfirmPhysicalReceiptRequest
    ) -> ItemCustodyResponse:
        """Storage member confirms physical receipt, logs condition, and generates custody reference."""
        rep = self.report_repo.get_by_id(receipt_in.report_id)
        if not rep:
            raise HTTPException(status_code=404, detail="Item report not found.")

        # Generate unique custody reference code: CUST-YYYY-XXXX
        year = datetime.now(timezone.utc).year
        random_suffix = secrets.token_hex(3).upper()
        ref_code = f"CUST-{year}-{random_suffix}"

        custody_data = {
            "report_id": str(receipt_in.report_id),
            "storage_location_id": str(receipt_in.storage_location_id),
            "custodian_id": str(current_user.id),
            "custody_reference_code": ref_code,
            "custody_status": CustodyStatus.IN_CUSTODY.value,
            "condition_description": receipt_in.condition_description,
            "condition_photo_url": receipt_in.condition_photo_url,
            "storage_bin_or_shelf": receipt_in.storage_bin_or_shelf,
            "received_at": datetime.now(timezone.utc).isoformat(),
        }

        created = self.custody_repo.create_custody(custody_data)

        # Update report status and custody status
        self.report_repo.update(
            rep.id,
            {
                "custody_status": CustodyStatus.IN_CUSTODY.value,
                "deposit_status": DepositStatus.ACCEPTED.value,
                "storage_location_id": str(receipt_in.storage_location_id),
            },
        )

        # Mark deposit request as accepted if provided
        if receipt_in.deposit_request_id:
            try:
                self.custody_repo.update_deposit_request(
                    receipt_in.deposit_request_id,
                    {"status": DepositStatus.ACCEPTED.value, "assigned_member_id": str(current_user.id)},
                )
            except Exception:
                pass

        return ItemCustodyResponse.model_validate(created)

    def confirm_handover(
        self, current_user: Profile, handover_in: HandoverConfirmRequest
    ) -> dict:
        """Storage member confirms physical handover to owner using OTP/ID verification."""
        custody = self.custody_repo.get_custody_by_id(handover_in.custody_id)
        if not custody:
            raise HTTPException(status_code=404, detail="Custody record not found.")

        claim = self.claim_repo.get_by_id(handover_in.claim_id)
        if not claim:
            raise HTTPException(status_code=404, detail="Claim record not found.")

        # Crucial Security Check: Never allow self-claim approval or unapproved claim pickup
        if claim.status != ClaimStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Item cannot be released: Ownership claim has not been verified and approved by an administrator.",
            )
        if claim.claimant_id == current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Security violation: Storage members cannot approve or release items for their own claims.",
            )

        now = datetime.now(timezone.utc)

        # Create immutable handover record
        handover_data = {
            "custody_id": str(custody.id),
            "claim_id": str(claim.id),
            "recipient_id": str(claim.claimant_id),
            "released_by_id": str(current_user.id),
            "verification_method": handover_in.verification_method,
            "notes": handover_in.notes,
            "completed_at": now.isoformat(),
        }
        self.custody_repo.create_handover(handover_data)

        # Release custody & mark item as recovered
        self.custody_repo.update_custody(
            custody.id,
            {"custody_status": CustodyStatus.RELEASED.value, "released_at": now.isoformat()},
        )
        self.report_repo.update(
            custody.report_id,
            {"status": ItemStatus.RECOVERED.value, "custody_status": CustodyStatus.RELEASED.value},
        )

        return {"message": "Handover successfully completed and item marked as RECOVERED.", "completed_at": now.isoformat()}

    def report_dispute(
        self, current_user: Profile, dispute_in: CustodyDisputeRequest
    ) -> ItemCustodyResponse:
        """Flag missing, damaged, or disputed physical custody items."""
        custody = self.custody_repo.get_custody_by_id(dispute_in.custody_id)
        if not custody:
            raise HTTPException(status_code=404, detail="Custody record not found.")

        updated = self.custody_repo.update_custody(
            custody.id,
            {
                "custody_status": CustodyStatus.DISPUTED.value,
                "dispute_details": dispute_in.dispute_details,
            },
        )
        self.report_repo.update(custody.report_id, {"custody_status": CustodyStatus.DISPUTED.value})

        return ItemCustodyResponse.model_validate(updated)
