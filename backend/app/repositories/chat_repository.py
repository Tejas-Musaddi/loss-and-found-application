"""
Repository for FindMate chat sessions and messages on public.chat_sessions / public.chat_messages.
"""

from typing import Any, Optional
from uuid import UUID
from app.core.supabase_client import get_supabase_admin_client
from app.models.tables import ChatMessage, ChatSession


class ChatRepository:
    """Data access layer for FindMate chat."""

    def __init__(self):
        self._sessions_table = "chat_sessions"
        self._messages_table = "chat_messages"

    @property
    def client(self):
        return get_supabase_admin_client()

    def create_session(self, session_data: dict[str, Any]) -> ChatSession:
        """Create a new chat session."""
        clean_data = {}
        for k, v in session_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            else:
                clean_data[k] = v

        res = self.client.table(self._sessions_table).insert(clean_data).execute()
        return ChatSession.model_validate(res.data[0])

    def get_session(self, session_id: UUID | str) -> Optional[ChatSession]:
        """Fetch session by ID."""
        res = (
            self.client.table(self._sessions_table)
            .select("*")
            .eq("id", str(session_id))
            .execute()
        )
        if res.data and len(res.data) > 0:
            return ChatSession.model_validate(res.data[0])
        return None

    def list_sessions_by_user(self, user_id: UUID | str) -> list[ChatSession]:
        """List all chat sessions for a user."""
        res = (
            self.client.table(self._sessions_table)
            .select("*")
            .eq("user_id", str(user_id))
            .order("updated_at", desc=True)
            .execute()
        )
        return [ChatSession.model_validate(row) for row in (res.data or [])]

    def create_message(self, message_data: dict[str, Any]) -> ChatMessage:
        """Store a chat message."""
        clean_data = {}
        for k, v in message_data.items():
            if isinstance(v, UUID):
                clean_data[k] = str(v)
            else:
                clean_data[k] = v

        res = self.client.table(self._messages_table).insert(clean_data).execute()
        return ChatMessage.model_validate(res.data[0])

    def list_messages(self, session_id: UUID | str) -> list[ChatMessage]:
        """Fetch conversation history for a session."""
        res = (
            self.client.table(self._messages_table)
            .select("*")
            .eq("session_id", str(session_id))
            .order("created_at", desc=False)
            .execute()
        )
        return [ChatMessage.model_validate(row) for row in (res.data or [])]
