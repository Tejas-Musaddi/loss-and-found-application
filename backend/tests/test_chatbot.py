"""
Unit & Integration tests for FindMate AI Assistant (Phase 9).
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
from fastapi.testclient import TestClient

from app.chatbot.orchestrator import FindMateOrchestrator
from app.chatbot.tools import FindMateToolExecutor
from app.main import app
from app.models.enums import ItemStatus, ReportType, UserRole
from app.models.tables import ChatMessage, ChatSession, ItemReport, Profile

client = TestClient(app)

MOCK_COMMUNITY_ID = uuid4()
MOCK_USER_ID = uuid4()


def create_user_profile() -> Profile:
    now = datetime.now(timezone.utc)
    return Profile(
        id=MOCK_USER_ID,
        community_id=MOCK_COMMUNITY_ID,
        full_name="Chat Tester",
        email="chattester@oakridge.edu",
        role=UserRole.MEMBER,
        is_verified=True,
        created_at=now,
        updated_at=now,
    )


class TestFindMateAuthorizedTools:
    """Test execution of the 8 allowed backend tools."""

    @patch("app.chatbot.tools.ReportService.create_report")
    def test_create_lost_report_tool(self, mock_create):
        user = create_user_profile()
        now = datetime.now(timezone.utc)
        rep = ItemReport(
            id=uuid4(),
            community_id=MOCK_COMMUNITY_ID,
            reporter_id=user.id,
            report_type=ReportType.LOST,
            title="Black Wallet",
            category="Bags & Wallets",
            description="Lost in library",
            location_name="Library",
            incident_date=now,
            status=ItemStatus.OPEN,
            created_at=now,
            updated_at=now,
        )
        mock_create.return_value = rep

        executor = FindMateToolExecutor()
        args = {
            "title": "Black Wallet",
            "category": "Bags & Wallets",
            "description": "Lost in library",
            "location_name": "Library",
        }
        res = executor.execute_tool("create_lost_report", args, user)
        assert res["status"] == "success"
        assert "report_id" in res

    @patch("app.chatbot.tools.ReportService.list_reports")
    def test_search_reports_tool(self, mock_list):
        from app.schemas.report import ReportListResponse, ReportResponse
        user = create_user_profile()
        mock_list.return_value = ReportListResponse(
            items=[], total=0, page=1, page_size=5, has_next=False
        )

        executor = FindMateToolExecutor()
        res = executor.execute_tool("search_reports", {"query": "Keys"}, user)
        assert res["status"] == "success"
        assert res["total_found"] == 0

    def test_get_application_help_tool(self):
        user = create_user_profile()
        executor = FindMateToolExecutor()
        res = executor.execute_tool("get_application_help", {"topic": "claims"}, user)
        assert res["status"] == "success"
        assert "claims" in res["help"].lower() or "claim" in res["help"].lower()


class TestFindMateChatEndpoints:
    """Test API routes for sessions and messaging."""

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.chatbot.orchestrator.ChatRepository.create_session")
    def test_create_chat_session(self, mock_create_sess, mock_get_profile, mock_verify):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        now = datetime.now(timezone.utc)
        sess = ChatSession(
            id=uuid4(),
            user_id=profile.id,
            community_id=MOCK_COMMUNITY_ID,
            title="Chat with FindMate",
            created_at=now,
            updated_at=now,
        )
        mock_create_sess.return_value = sess

        response = client.post(
            "/api/chat/sessions",
            headers={"Authorization": "Bearer valid-token"},
            json={"title": "Chat with FindMate"},
        )

        assert response.status_code == 201
        assert response.json()["title"] == "Chat with FindMate"

    @patch("app.core.security.verify_supabase_jwt")
    @patch("app.core.security._profile_repo.get_by_id")
    @patch("app.chatbot.orchestrator.ChatRepository.get_session")
    @patch("app.chatbot.orchestrator.ChatRepository.create_message")
    @patch("app.chatbot.orchestrator.ChatRepository.list_messages")
    def test_chat_message_turn_with_fallback(
        self, mock_list_msg, mock_create_msg, mock_get_sess, mock_get_profile, mock_verify
    ):
        profile = create_user_profile()
        mock_verify.return_value = {"id": str(profile.id), "email": profile.email}
        mock_get_profile.return_value = profile

        now = datetime.now(timezone.utc)
        sess_id = uuid4()
        sess = ChatSession(
            id=sess_id,
            user_id=profile.id,
            community_id=MOCK_COMMUNITY_ID,
            title="Chat",
            created_at=now,
            updated_at=now,
        )
        mock_get_sess.return_value = sess

        u_msg = ChatMessage(id=uuid4(), session_id=sess_id, sender_role="user", content="How do claims work?", created_at=now)
        a_msg = ChatMessage(id=uuid4(), session_id=sess_id, sender_role="assistant", content="Here is how claims work...", created_at=now)

        mock_create_msg.side_effect = [u_msg, a_msg]
        mock_list_msg.return_value = [u_msg]

        response = client.post(
            f"/api/chat/sessions/{sess_id}/messages",
            headers={"Authorization": "Bearer valid-token"},
            json={"content": "How do claims work?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "assistant_message" in data
        assert "user_message" in data
