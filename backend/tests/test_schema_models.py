"""
Unit tests for Database Models and Migrations (Phase 2 & Phase 1 Three-Portal Architecture).
"""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import pytest
from pydantic import ValidationError

from app.models import (
    ApplicationStatus,
    AuditLog,
    ChatMessage,
    ChatSession,
    Claim,
    ClaimStatus,
    Community,
    CustodyStatus,
    DepositRequest,
    DepositStatus,
    FeedbackRating,
    HandoverRecord,
    Institution,
    ItemCustody,
    ItemReport,
    ItemStatus,
    MatchFeedback,
    Notification,
    NotificationType,
    OrganizationType,
    PartnerAgreement,
    Profile,
    Recovery,
    ReportType,
    StorageLocation,
    StorageMembership,
    StorageType,
    SupportTicket,
    SupportTicketStatus,
    TicketPriority,
    UserRole,
)


class TestEnumDefinitions:
    """Verify all enums match system specifications."""

    def test_user_roles(self):
        assert set(UserRole) == {
            UserRole.MEMBER,
            UserRole.ADMINISTRATOR,
            UserRole.SECURITY,
            UserRole.STORAGE_MEMBER,
            UserRole.INSTITUTION_ADMIN,
            UserRole.GLOBAL_ADMIN,
        }

    def test_three_portal_enums(self):
        assert set(StorageType) == {StorageType.INDIVIDUAL, StorageType.ORGANIZATION}
        assert set(OrganizationType) == {
            OrganizationType.COLLEGE,
            OrganizationType.SCHOOL,
            OrganizationType.UNIVERSITY,
            OrganizationType.SHOP,
            OrganizationType.OFFICE,
            OrganizationType.OTHER,
        }
        assert set(ApplicationStatus) == {
            ApplicationStatus.PENDING,
            ApplicationStatus.MORE_INFO_REQUESTED,
            ApplicationStatus.APPROVED,
            ApplicationStatus.REJECTED,
            ApplicationStatus.SUSPENDED,
        }
        assert set(DepositStatus) == {
            DepositStatus.AWAITING_DEPOSIT,
            DepositStatus.REQUESTED,
            DepositStatus.ACCEPTED,
            DepositStatus.REJECTED,
            DepositStatus.EXPIRED,
        }
        assert set(CustodyStatus) == {
            CustodyStatus.NOT_IN_CUSTODY,
            CustodyStatus.IN_CUSTODY,
            CustodyStatus.TRANSFERRED,
            CustodyStatus.RELEASED,
            CustodyStatus.DISPUTED,
        }
        assert set(TicketPriority) == {
            TicketPriority.LOW,
            TicketPriority.MEDIUM,
            TicketPriority.HIGH,
            TicketPriority.URGENT,
        }
        assert set(SupportTicketStatus) == {
            SupportTicketStatus.OPEN,
            SupportTicketStatus.IN_PROGRESS,
            SupportTicketStatus.RESOLVED,
            SupportTicketStatus.CLOSED,
        }

    def test_report_types(self):
        assert set(ReportType) == {ReportType.LOST, ReportType.FOUND}

    def test_item_statuses(self):
        assert set(ItemStatus) == {
            ItemStatus.OPEN,
            ItemStatus.CLAIMED,
            ItemStatus.RECOVERED,
            ItemStatus.CLOSED,
        }

    def test_claim_statuses(self):
        assert set(ClaimStatus) == {
            ClaimStatus.SUBMITTED,
            ClaimStatus.UNDER_REVIEW,
            ClaimStatus.APPROVED,
            ClaimStatus.REJECTED,
            ClaimStatus.WITHDRAWN,
        }

    def test_feedback_ratings(self):
        assert set(FeedbackRating) == {
            FeedbackRating.RELEVANT,
            FeedbackRating.IRRELEVANT,
        }

    def test_notification_types(self):
        assert set(NotificationType) == {
            NotificationType.MATCH_FOUND,
            NotificationType.CLAIM_SUBMITTED,
            NotificationType.CLAIM_UPDATED,
            NotificationType.HANDOVER_SCHEDULED,
            NotificationType.SYSTEM_ALERT,
        }


class TestModelInstantiation:
    """Verify Pydantic models validate and instantiate correctly."""

    def test_community_model(self):
        now = datetime.now(timezone.utc)
        c = Community(
            id=uuid4(),
            name="Oakridge Tech",
            slug="oakridge-tech",
            created_at=now,
            updated_at=now,
        )
        assert c.name == "Oakridge Tech"
        assert c.is_active is True

    def test_institution_model(self):
        now = datetime.now(timezone.utc)
        inst = Institution(
            id=uuid4(),
            name="Apex Institute of Technology",
            slug="apex-tech",
            institution_type=OrganizationType.COLLEGE,
            designated_department="Student Welfare",
            responsible_officer_name="Prof. Sharma",
            building_and_room="Room 104",
            created_at=now,
            updated_at=now,
        )
        assert inst.slug == "apex-tech"
        assert inst.institution_type == OrganizationType.COLLEGE
        assert inst.is_active is True

    def test_storage_membership_model(self):
        now = datetime.now(timezone.utc)
        sm = StorageMembership(
            id=uuid4(),
            user_id=uuid4(),
            membership_type=StorageType.INDIVIDUAL,
            safe_dropoff_address="42 Green Park",
            agreement_accepted=True,
            status=ApplicationStatus.PENDING,
            created_at=now,
            updated_at=now,
        )
        assert sm.membership_type == StorageType.INDIVIDUAL
        assert sm.status == ApplicationStatus.PENDING
        assert sm.storage_capacity == 20

    def test_storage_location_model(self):
        now = datetime.now(timezone.utc)
        loc = StorageLocation(
            id=uuid4(),
            name="Campus Security Desk",
            location_type=StorageType.ORGANIZATION,
            address="Admin Block Room 101",
            is_public_drop_point=True,
            created_at=now,
            updated_at=now,
        )
        assert loc.is_public_drop_point is True
        assert loc.current_inventory_count == 0

    def test_deposit_and_custody_models(self):
        now = datetime.now(timezone.utc)
        rep_id = uuid4()
        loc_id = uuid4()
        user_id = uuid4()

        dep = DepositRequest(
            id=uuid4(),
            report_id=rep_id,
            depositor_id=user_id,
            storage_location_id=loc_id,
            status=DepositStatus.REQUESTED,
            created_at=now,
            updated_at=now,
        )
        assert dep.status == DepositStatus.REQUESTED

        cust = ItemCustody(
            id=uuid4(),
            report_id=rep_id,
            storage_location_id=loc_id,
            custodian_id=user_id,
            custody_reference_code="CUST-2026-0001",
            custody_status=CustodyStatus.IN_CUSTODY,
            received_at=now,
            created_at=now,
            updated_at=now,
        )
        assert cust.custody_reference_code == "CUST-2026-0001"
        assert cust.custody_status == CustodyStatus.IN_CUSTODY

    def test_support_ticket_model(self):
        now = datetime.now(timezone.utc)
        t = SupportTicket(
            id=uuid4(),
            user_id=uuid4(),
            category="Storage Issue",
            subject="Cannot find drop point",
            description="The campus drop point was locked during posted hours.",
            priority=TicketPriority.HIGH,
            status=SupportTicketStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        assert t.priority == TicketPriority.HIGH
        assert t.status == SupportTicketStatus.OPEN

    def test_profile_model_defaults(self):
        now = datetime.now(timezone.utc)
        p = Profile(
            id=uuid4(),
            full_name="Alex Student",
            email="alex@oakridge.edu",
            created_at=now,
            updated_at=now,
        )
        assert p.role == UserRole.MEMBER
        assert p.is_verified is False
        assert p.is_active is True

    def test_item_report_model(self):
        now = datetime.now(timezone.utc)
        rep = ItemReport(
            id=uuid4(),
            community_id=uuid4(),
            reporter_id=uuid4(),
            report_type=ReportType.LOST,
            title="Black Leather Wallet",
            category="Bags & Wallets",
            description="Lost near campus library",
            location_name="Campus Library",
            incident_date=now,
            private_details="Contains student ID ending in 42",
            created_at=now,
            updated_at=now,
        )
        assert rep.status == ItemStatus.OPEN
        assert rep.deposit_status == DepositStatus.AWAITING_DEPOSIT
        assert rep.custody_status == CustodyStatus.NOT_IN_CUSTODY
        assert rep.match_count == 0
        assert rep.private_details is not None

    def test_claim_model(self):
        now = datetime.now(timezone.utc)
        claim = Claim(
            id=uuid4(),
            report_id=uuid4(),
            claimant_id=uuid4(),
            claim_reason="It belongs to me",
            proof_description="Has blue sticker on back",
            created_at=now,
            updated_at=now,
        )
        assert claim.status == ClaimStatus.SUBMITTED
        assert claim.reviewed_by is None

    def test_recovery_model(self):
        now = datetime.now(timezone.utc)
        rec = Recovery(
            id=uuid4(),
            claim_id=uuid4(),
            report_id=uuid4(),
            custody_location="Security Desk Room 102",
            security_officer_id=uuid4(),
            recipient_id=uuid4(),
            verification_method="Photo ID Verification",
            handover_completed_at=now,
            created_at=now,
            updated_at=now,
        )
        assert rec.custody_location == "Security Desk Room 102"

    def test_chat_models(self):
        now = datetime.now(timezone.utc)
        session_id = uuid4()
        session = ChatSession(
            id=session_id,
            user_id=uuid4(),
            community_id=uuid4(),
            created_at=now,
            updated_at=now,
        )
        msg = ChatMessage(
            id=uuid4(),
            session_id=session_id,
            sender_role="user",
            content="I lost my wallet yesterday",
            created_at=now,
        )
        assert session.title == "Chat with FindMate"
        assert msg.sender_role == "user"

    def test_match_feedback_model(self):
        now = datetime.now(timezone.utc)
        fb = MatchFeedback(
            id=uuid4(),
            lost_report_id=uuid4(),
            found_report_id=uuid4(),
            user_id=uuid4(),
            rating=FeedbackRating.RELEVANT,
            match_score=85.5,
            created_at=now,
        )
        assert fb.rating == FeedbackRating.RELEVANT
        assert fb.match_score == 85.5


class TestMigrationFiles:
    """Verify migration and seed SQL files exist and contain required statements."""

    @pytest.fixture
    def migration_dir(self):
        return Path(__file__).resolve().parent.parent.parent / "supabase"

    def test_initial_schema_migration_exists(self, migration_dir):
        schema_file = migration_dir / "migrations" / "20261111000001_initial_schema.sql"
        assert schema_file.exists(), "Initial schema migration missing"
        content = schema_file.read_text(encoding="utf-8")
        tables = [
            "communities",
            "profiles",
            "item_reports",
            "claims",
            "recoveries",
            "notifications",
            "chat_sessions",
            "chat_messages",
            "audit_logs",
            "match_feedback",
        ]
        for tbl in tables:
            assert f"CREATE TABLE IF NOT EXISTS public.{tbl}" in content, f"Table {tbl} not created"

    def test_three_portal_migration_exists(self, migration_dir):
        portal_file = migration_dir / "migrations" / "20261112000001_three_portal_architecture.sql"
        assert portal_file.exists(), "Three-portal migration missing"
        content = portal_file.read_text(encoding="utf-8")
        new_tables = [
            "institutions",
            "partner_agreements",
            "storage_memberships",
            "storage_locations",
            "deposit_requests",
            "item_custody",
            "handover_records",
            "support_tickets",
        ]
        for tbl in new_tables:
            assert f"CREATE TABLE IF NOT EXISTS public.{tbl}" in content, f"Table {tbl} not created"

    def test_rls_migration_exists(self, migration_dir):
        rls_file = migration_dir / "migrations" / "20261111000002_row_level_security.sql"
        assert rls_file.exists(), "RLS migration missing"
        content = rls_file.read_text(encoding="utf-8")
        assert "ENABLE ROW LEVEL SECURITY" in content
        assert "CREATE POLICY" in content
        assert "public.is_admin()" in content

    def test_seed_file_exists(self, migration_dir):
        seed_file = migration_dir / "seed.sql"
        assert seed_file.exists(), "Seed SQL file missing"
        content = seed_file.read_text(encoding="utf-8")
        assert "INSERT INTO public.communities" in content
