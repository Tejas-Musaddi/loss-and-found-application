"""
Pydantic schemas for FindMate AI chat sessions and messages.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class ChatSessionCreate(BaseModel):
    """Payload to start a new chat session."""

    title: Optional[str] = Field("Chat with FindMate", max_length=150)
    context: Optional[dict[str, Any]] = Field(default_factory=dict)


class ChatSessionResponse(BaseModel):
    """Chat session representation."""

    id: UUID
    user_id: UUID
    community_id: UUID
    title: str
    context: dict[str, Any] = Field(default_factory=dict)
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatMessageCreate(BaseModel):
    """User message payload."""

    content: str = Field(..., min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    """Chat message response."""

    id: UUID
    session_id: UUID
    sender_role: str  # 'user', 'assistant', 'system', 'tool'
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatTurnResponse(BaseModel):
    """Response returned when a user sends a chat message."""

    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    action_performed: Optional[str] = None
    structured_data: Optional[dict[str, Any]] = None
