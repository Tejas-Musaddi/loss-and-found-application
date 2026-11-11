"""
Unit & Integration tests for Claims and Recovery Workflows (Phase 8).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.enums import ClaimStatus, ItemStatus, ReportType, UserRole
from app.models.tables import Claim, ItemReport, Profile, Recovery

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
CLAIMANT_ID = uuid4()
FINDER_ID = uuid4()
ADMIN_ID = uuid4()
SECURITY_ID = uuid4()


def create_profile(user_id: UUID, role: UserRole) -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id,
        community_id=MOCK_COMMUNITY_ID,
        full_name=f"User {role.value}",
        email=f"{role.value.lower()}@oakridge.edu",
        role=role,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


def create_found_report(status: ItemStatus = ItemStatus.OPEN) -> ItemReport:
    now = datetime.now(timezone.utc)
    return ItemReport(
        id=uuid4(),
        community_id=MOCK_COMMUNITY_ID,
        reporter_id=FINDER_ID,
        report_type=ReportType.FOUND,
        title="Found Leather Wallet",
        category="Bags & Wallets",
        description="Found at Library desk.",
        location_name="Library",
        incident_date=now,
        status=status,
        created_at=now,
        updated_at=now,
    )


class TestClaimSubmission:
    """Tests for POST /api/reports/{id}/claims."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.claim_service.ReportRepository.get_by_id")
    @patch("app.services.claim_service.ClaimRepository.get_existing_active_claim")
    @patch("app.services.claim_service.ClaimRepository.create")
    def test_submit_claim_success(
        self, mock_create, mock_existing, mock_get_rep, mock_get_profile, mock_verify
    ):
        claimant = create_profile(CLAIMANT_ID, UserRole.MEMBER)
        mock_verify.return_value = {"id": str(claimant.id), "email": claimant.email}
        mock_get_profile.return_value = claimant

        report = create_found_report()
        mock_get_rep.return_value = report
        mock_existing.return_value = None

        now = datetime.now(timezone.utc)
        claim = Claim(
            id=uuid4(),
            report_id=report.id,
            claimant_id=claimant.id,
            claim_reason="Matches my lost wallet",
            proof_description="ID card ending in 42 inside",
            status=ClaimStatus.SUBMITTED,
            created_at=now,
            updated_at=now,
        )
        mock_create.return_value = claim

        payload = {
            "claim_reason": "Matches my lost wallet",
            "proof_description": "ID card ending in 42 inside",
        }

        response = client.post(
            f"/api/reports/{report.id}/claims",
            headers={"Authorization": "Bearer valid-token"},
            json=payload,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "SUBMITTED"
        assert data["proof_description"] == "ID card ending in 42 inside"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.claim_service.ReportRepository.get_by_id")
    def test_submit_claim_on_own_found_item_rejected(
        self, mock_get_rep, mock_get_profile, mock_verify
    ):
        finder = create_profile(FINDER_ID, UserRole.MEMBER)
        mock_verify.return_value = {"id": str(finder.id), "email": finder.email}
        mock_get_profile.return_value = finder

        report = create_found_report()
        mock_get_rep.return_value = report  # reported by FINDER_ID

        response = client.post(
            f"/api/reports/{report.id}/claims",
            headers={"Authorization": "Bearer valid-token"},
            json={"claim_reason": "Testing", "proof_description": "Proof"},
        )

        assert response.status_code == 400
        assert "cannot submit a claim on an item that you reported finding" in response.json()["detail"]


class TestClaimDecisionAndRecovery:
    """Tests for Admin Decisions and Security Handover."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.claim_service.ClaimRepository.get_by_id")
    @patch("app.services.claim_service.ClaimRepository.update")
    @patch("app.services.claim_service.ReportRepository.update")
    def test_admin_approves_claim(
        self, mock_rep_update, mock_claim_update, mock_get_claim, mock_get_profile, mock_verify
    ):
        admin = create_profile(ADMIN_ID, UserRole.ADMINISTRATOR)
        mock_verify.return_value = {"id": str(admin.id), "email": admin.email}
        mock_get_profile.return_value = admin

        now = datetime.now(timezone.utc)
        report_id = uuid4()
        claim = Claim(
            id=uuid4(),
            report_id=report_id,
            claimant_id=CLAIMANT_ID,
            claim_reason="Matches wallet",
            proof_description="Proof details",
            status=ClaimStatus.SUBMITTED,
            created_at=now,
            updated_at=now,
        )
        mock_get_claim.return_value = claim

        approved_claim = claim.model_copy(update={"status": ClaimStatus.APPROVED, "reviewed_by": admin.id})
        mock_claim_update.return_value = approved_claim

        response = client.patch(
            f"/api/admin/claims/{claim.id}/decision",
            headers={"Authorization": "Bearer valid-token"},
            json={"status": "APPROVED", "review_notes": "Valid student ID verified."},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "APPROVED"
        mock_rep_update.assert_called_with(report_id, {"status": "CLAIMED"})

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    def test_member_cannot_decide_claim(self, mock_get_profile, mock_verify):
        member = create_profile(CLAIMANT_ID, UserRole.MEMBER)
        mock_verify.return_value = {"id": str(member.id), "email": member.email}
        mock_get_profile.return_value = member

        response = client.patch(
            f"/api/admin/claims/{uuid4()}/decision",
            headers={"Authorization": "Bearer valid-token"},
            json={"status": "APPROVED"},
        )
        assert response.status_code == 403

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.services.recovery_service.ClaimRepository.get_by_id")
    @patch("app.services.recovery_service.RecoveryRepository.get_by_claim_id")
    @patch("app.services.recovery_service.RecoveryRepository.create")
    @patch("app.services.recovery_service.ReportRepository.update")
    def test_security_records_handover(
        self, mock_rep_update, mock_create_rec, mock_get_rec, mock_get_claim, mock_get_profile, mock_verify
    ):
        security = create_profile(SECURITY_ID, UserRole.SECURITY)
        mock_verify.return_value = {"id": str(security.id), "email": security.email}
        mock_get_profile.return_value = security

        now = datetime.now(timezone.utc)
        report_id = uuid4()
        claim = Claim(
            id=uuid4(),
            report_id=report_id,
            claimant_id=CLAIMANT_ID,
            claim_reason="Matches wallet",
            proof_description="Proof details",
            status=ClaimStatus.APPROVED,
            created_at=now,
            updated_at=now,
        )
        mock_get_claim.return_value = claim
        mock_get_rec.return_value = None  # No prior handover

        recovery = Recovery(
            id=uuid4(),
            claim_id=claim.id,
            report_id=report_id,
            custody_location="Campus Security Desk Room 102",
            storage_bin_or_shelf="Locker B-4",
            security_officer_id=security.id,
            recipient_id=CLAIMANT_ID,
            verification_method="Student Photo ID Verification",
            handover_notes="Handed over in person.",
            handover_completed_at=now,
            created_at=now,
            updated_at=now,
        )
        mock_create_rec.return_value = recovery

        payload = {
            "custody_location": "Campus Security Desk Room 102",
            "storage_bin_or_shelf": "Locker B-4",
            "recipient_id": str(CLAIMANT_ID),
            "verification_method": "Student Photo ID Verification",
            "handover_notes": "Handed over in person.",
        }

        response = client.post(
            f"/api/claims/{claim.id}/handover",
            headers={"Authorization": "Bearer valid-token"},
            json=payload,
        )

        assert response.status_code == 201
        assert response.json()["verification_method"] == "Student Photo ID Verification"
        # Item report transitions to RECOVERED
        mock_rep_update.assert_called_with(report_id, {"status": "RECOVERED"})
