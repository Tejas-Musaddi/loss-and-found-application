"""
FindMate AI Chatbot API routes.
"""

from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.chatbot.orchestrator import FindMateOrchestrator
from app.core.security import get_current_user
from app.models.tables import Profile
from app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    ChatTurnResponse,
)

router = APIRouter(prefix="/chat", tags=["FindMate AI Chat"])
_orchestrator = FindMateOrchestrator()


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new FindMate chat session",
    description="Initializes a conversation session for the authenticated user.",
)
async def create_chat_session(
    session_in: ChatSessionCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ChatSessionResponse:
    """Start chat session."""
    return _orchestrator.create_session(current_user, title=session_in.title)


@router.get(
    "/sessions",
    response_model=list[ChatSessionResponse],
    status_code=status.HTTP_200_OK,
    summary="List user's chat sessions",
    description="Retrieve all past and active chat sessions for the caller.",
)
async def list_chat_sessions(
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> list[ChatSessionResponse]:
    """List sessions."""
    return _orchestrator.list_sessions(current_user)


@router.get(
    "/sessions/{id}/messages",
    response_model=list[ChatMessageResponse],
    status_code=status.HTTP_200_OK,
    summary="Get chat session message history",
    description="Retrieve chronological messages for a conversation session.",
)
async def get_session_messages(
    id: UUID,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> list[ChatMessageResponse]:
    """Retrieve message history."""
    return _orchestrator.get_messages(id, current_user)


@router.post(
    "/sessions/{id}/messages",
    response_model=ChatTurnResponse,
    status_code=status.HTTP_200_OK,
    summary="Send a message to FindMate",
    description="Submits a user message, executes any authorized backend tools, and returns the AI response.",
)
async def send_chat_message(
    id: UUID,
    message_in: ChatMessageCreate,
    current_user: Annotated[Profile, Depends(get_current_user)],
) -> ChatTurnResponse:
    """Send message to FindMate AI."""
    return await _orchestrator.handle_turn(id, message_in.content, current_user)
