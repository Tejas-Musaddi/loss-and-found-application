"""
Unit tests for Database Models and Migrations (Phase 2).
"""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import pytest
from pydantic import ValidationError

from app.models import (
    AuditLog,
    ChatMessage,
    ChatSession,
    Claim,
    ClaimStatus,
    Community,
    FeedbackRating,
    ItemReport,
    ItemStatus,
    MatchFeedback,
    Notification,
    NotificationType,
    Profile,
    Recovery,
    ReportType,
    UserRole,
)


class TestEnumDefinitions:
    """Verify all enums match system specifications."""

    def test_user_roles(self):
        assert set(UserRole) == {
            UserRole.MEMBER,
            UserRole.ADMINISTRATOR,
            UserRole.SECURITY,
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
        # Locate project root relative to backend/tests
        return Path(__file__).resolve().parent.parent.parent / "supabase"

    def test_initial_schema_migration_exists(self, migration_dir):
        schema_file = migration_dir / "migrations" / "20261111000001_initial_schema.sql"
        assert schema_file.exists(), "Initial schema migration missing"
        content = schema_file.read_text(encoding="utf-8")
        # Ensure all 10 tables are created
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
