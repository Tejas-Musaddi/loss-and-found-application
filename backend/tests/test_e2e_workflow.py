"""
Phase 11: Comprehensive End-to-End Workflow Integration Test.
Simulates the complete lifecycle:
1. Lost Report Created by Member A
2. Found Report Created by Member B
3. Matching Engine identifies high-confidence match
4. Claim submitted by Member A with confidential proof
5. Administrator reviews and approves claim -> status transitions to CLAIMED
6. Security Officer verifies custody queue and records physical handover -> status transitions to RECOVERED
7. Handover logged in audit trail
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

COMMUNITY_ID = uuid4()
MEMBER_A_ID = uuid4()
MEMBER_B_ID = uuid4()
ADMIN_ID = uuid4()
SECURITY_ID = uuid4()


def make_profile(user_id: UUID, role: UserRole, name: str, email: str) -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=user_id,
        community_id=COMMUNITY_ID,
        full_name=name,
        email=email,
        role=role,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestFullLifecycleE2E:
    """End-to-End Simulation of the complete Lost & Found recovery workflow."""

    def test_complete_lost_found_claim_recovery_lifecycle(self):
        now = datetime.now(timezone.utc)

        # ── Setup User Profiles ──
        member_a = make_profile(MEMBER_A_ID, UserRole.MEMBER, "Alice Student", "alice@oakridge.edu")
        member_b = make_profile(MEMBER_B_ID, UserRole.MEMBER, "Bob Finder", "bob@oakridge.edu")
        admin = make_profile(ADMIN_ID, UserRole.ADMINISTRATOR, "Admin Sarah", "admin@oakridge.edu")
        officer = make_profile(SECURITY_ID, UserRole.SECURITY, "Officer Dave", "security@oakridge.edu")

        # ── Step 1: Member A creates a LOST report ──
        lost_report_id = uuid4()
        lost_report = ItemReport(
            id=lost_report_id,
            community_id=COMMUNITY_ID,
            reporter_id=member_a.id,
            report_type=ReportType.LOST,
            title="Matte Black Dell XPS 15",
            category="Electronics",
            color="Black",
            brand="Dell",
            description="Left on 2nd floor library study desk.",
            location_name="Campus Library",
            location_details="2nd Floor, Desk 14",
            incident_date=now,
            private_details="Service tag ending in 9874, sticker of Python logo on palmrest",
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=member_a), \
             patch("app.services.report_service.ReportRepository.create", return_value=lost_report):

            mock_verify.return_value = {"id": str(member_a.id), "email": member_a.email}

            resp = client.post(
                "/api/reports",
                headers={"Authorization": "Bearer token-alice"},
                json={
                    "title": "Matte Black Dell XPS 15",
                    "report_type": "LOST",
                    "category": "Electronics",
                    "color": "Black",
                    "brand": "Dell",
                    "description": "Left on 2nd floor library study desk.",
                    "location_name": "Campus Library",
                    "incident_date": now.isoformat(),
                    "private_details": "Service tag ending in 9874, sticker of Python logo on palmrest",
                },
            )
            assert resp.status_code == 201
            assert resp.json()["id"] == str(lost_report_id)

        # ── Step 2: Member B creates a FOUND report ──
        found_report_id = uuid4()
        found_report = ItemReport(
            id=found_report_id,
            community_id=COMMUNITY_ID,
            reporter_id=member_b.id,
            report_type=ReportType.FOUND,
            title="Black Dell XPS Laptop",
            category="Electronics",
            color="Black",
            brand="Dell",
            description="Found left on library study desk. Turned into Main Security.",
            location_name="Campus Library",
            location_details="Main Security Desk Room 102",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=member_b), \
             patch("app.services.report_service.ReportRepository.create", return_value=found_report):

            mock_verify.return_value = {"id": str(member_b.id), "email": member_b.email}

            resp = client.post(
                "/api/reports",
                headers={"Authorization": "Bearer token-bob"},
                json={
                    "title": "Black Dell XPS Laptop",
                    "report_type": "FOUND",
                    "category": "Electronics",
                    "color": "Black",
                    "brand": "Dell",
                    "description": "Found left on library study desk. Turned into Main Security.",
                    "location_name": "Campus Library",
                    "location_details": "Main Security Desk Room 102",
                    "incident_date": now.isoformat(),
                },
            )
            assert resp.status_code == 201
            assert resp.json()["id"] == str(found_report_id)

        # ── Step 3: Member A requests Potential Matches ──
        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=member_a), \
             patch("app.services.matching_service.ReportRepository.get_by_id", return_value=lost_report), \
             patch("app.services.matching_service.ReportRepository.list_reports", return_value=([found_report], 1)), \
             patch("app.services.matching_service.ReportRepository.update"):

            mock_verify.return_value = {"id": str(member_a.id), "email": member_a.email}

            resp = client.get(
                f"/api/reports/{lost_report_id}/matches",
                headers={"Authorization": "Bearer token-alice"},
            )
            assert resp.status_code == 200
            matches_data = resp.json()["matches"]
            assert len(matches_data) == 1
            top_match = matches_data[0]
            assert top_match["report"]["id"] == str(found_report_id)
            assert top_match["match_score"] >= 80.0  # High confidence match

        # ── Step 4: Member A submits an Ownership Claim ──
        claim_id = uuid4()
        submitted_claim = Claim(
            id=claim_id,
            report_id=found_report_id,
            claimant_id=member_a.id,
            claim_reason="Matches the XPS 15 laptop I lost at the library.",
            proof_description="Service tag 9874, Python sticker on right corner of palmrest.",
            status=ClaimStatus.SUBMITTED,
            created_at=now,
            updated_at=now,
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=member_a), \
             patch("app.services.claim_service.ReportRepository.get_by_id", return_value=found_report), \
             patch("app.services.claim_service.ClaimRepository.get_existing_active_claim", return_value=None), \
             patch("app.services.claim_service.ClaimRepository.create", return_value=submitted_claim):

            mock_verify.return_value = {"id": str(member_a.id), "email": member_a.email}

            resp = client.post(
                f"/api/reports/{found_report_id}/claims",
                headers={"Authorization": "Bearer token-alice"},
                json={
                    "claim_reason": "Matches the XPS 15 laptop I lost at the library.",
                    "proof_description": "Service tag 9874, Python sticker on right corner of palmrest.",
                },
            )
            assert resp.status_code == 201
            assert resp.json()["status"] == "SUBMITTED"

        # ── Step 5: Administrator verifies proof and Approves Claim ──
        approved_claim = submitted_claim.model_copy(
            update={"status": ClaimStatus.APPROVED, "reviewed_by": admin.id}
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=admin), \
             patch("app.services.claim_service.ClaimRepository.get_by_id", return_value=submitted_claim), \
             patch("app.services.claim_service.ClaimRepository.update", return_value=approved_claim), \
             patch("app.services.claim_service.ReportRepository.update") as mock_rep_update:

            mock_verify.return_value = {"id": str(admin.id), "email": admin.email}

            resp = client.patch(
                f"/api/admin/claims/{claim_id}/decision",
                headers={"Authorization": "Bearer token-admin"},
                json={
                    "status": "APPROVED",
                    "review_notes": "Claimant serial tag and Python sticker photo confirmed.",
                },
            )
            assert resp.status_code == 200
            assert resp.json()["status"] == "APPROVED"
            # Item status updated to CLAIMED
            mock_rep_update.assert_called_with(found_report_id, {"status": "CLAIMED"})

        # ── Step 6: Security Officer checks Custody Queue ──
        from app.schemas.admin import SecurityCustodyItem
        custody_item = SecurityCustodyItem(
            claim_id=claim_id,
            report_id=found_report_id,
            item_title="Black Dell XPS Laptop",
            category="Electronics",
            location_found="Campus Library",
            finder_name="Bob Finder",
            claimant_id=member_a.id,
            claimant_name="Alice Student",
            claimant_email="alice@oakridge.edu",
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=officer), \
             patch("app.services.security_service.SecurityService.list_approved_custody_queue", return_value=[custody_item]):

            mock_verify.return_value = {"id": str(officer.id), "email": officer.email}

            resp = client.get(
                "/api/security/custody",
                headers={"Authorization": "Bearer token-officer"},
            )
            assert resp.status_code == 200
            queue = resp.json()
            assert len(queue) == 1
            assert queue[0]["claimant_name"] == "Alice Student"

        # ── Step 7: Security Officer records physical Handover ──
        recovery_id = uuid4()
        completed_recovery = Recovery(
            id=recovery_id,
            claim_id=claim_id,
            report_id=found_report_id,
            custody_location="Main Security Desk Room 102",
            storage_bin_or_shelf="Locker E-03",
            security_officer_id=officer.id,
            recipient_id=member_a.id,
            verification_method="Student Photo ID Card Verification",
            handover_notes="Claimant Alice verified in person with campus photo ID.",
            handover_completed_at=now,
            created_at=now,
            updated_at=now,
        )

        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=officer), \
             patch("app.services.recovery_service.ClaimRepository.get_by_id", return_value=approved_claim), \
             patch("app.services.recovery_service.RecoveryRepository.get_by_claim_id", return_value=None), \
             patch("app.services.recovery_service.RecoveryRepository.create", return_value=completed_recovery), \
             patch("app.services.recovery_service.ReportRepository.update") as mock_rep_update_rec:

            mock_verify.return_value = {"id": str(officer.id), "email": officer.email}

            resp = client.post(
                f"/api/claims/{claim_id}/handover",
                headers={"Authorization": "Bearer token-officer"},
                json={
                    "custody_location": "Main Security Desk Room 102",
                    "storage_bin_or_shelf": "Locker E-03",
                    "recipient_id": str(member_a.id),
                    "verification_method": "Student Photo ID Card Verification",
                    "handover_notes": "Claimant Alice verified in person with campus photo ID.",
                },
            )
            assert resp.status_code == 201
            assert resp.json()["verification_method"] == "Student Photo ID Card Verification"
            # Item status updated to RECOVERED
            mock_rep_update_rec.assert_called_with(found_report_id, {"status": "RECOVERED"})

        # ── Step 8: Handover appears in Admin Recoveries Audit Trail ──
        with patch("app.core.security.verify_supabase_jwt") as mock_verify, \
             patch("app.core.security._profile_repo.get_by_id", return_value=admin), \
             patch("app.services.recovery_service.RecoveryRepository.list_all", return_value=([completed_recovery], 1)):

            mock_verify.return_value = {"id": str(admin.id), "email": admin.email}

            resp = client.get(
                "/api/admin/recoveries",
                headers={"Authorization": "Bearer token-admin"},
            )
            assert resp.status_code == 200
            audit_records = resp.json()
            assert len(audit_records) == 1
            assert audit_records[0]["id"] == str(recovery_id)
