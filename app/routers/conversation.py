"""
Conversation router for MemoryCore API.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_session
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.conversation import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
    MessageCreate,
)
from app.services.claude_service import ClaudeService
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def get_conversation_repository(
    session: AsyncSession = Depends(get_session),
) -> ConversationRepository:
    """Dependency for conversation repository."""
    return ConversationRepository(session)


def get_memory_service(
    session: AsyncSession = Depends(get_session),
) -> MemoryService:
    """Dependency for memory service."""
    return MemoryService(session)


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Start a new conversation."""
    conversation = await repository.create(conversation_data)
    return ConversationResponse.model_validate(conversation)


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: UUID,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Get a conversation by ID."""
    conversation = await repository.get_by_id(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return ConversationResponse.model_validate(conversation)


@router.get("/user/{user_id}", response_model=list[ConversationListResponse])
async def get_user_conversations(
    user_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = False,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Get all conversations for a user."""
    conversations = await repository.get_by_user(
        user_id=user_id,
        skip=skip,
        limit=limit,
        active_only=active_only,
    )
    return [
        ConversationListResponse(
            id=c.id,
            title=c.title,
            summary=c.summary,
            message_count=c.message_count,
            is_active=c.is_active,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in conversations
    ]


@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: UUID,
    conversation_data: ConversationUpdate,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Update a conversation."""
    conversation = await repository.update(conversation_id, conversation_data)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return ConversationResponse.model_validate(conversation)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Delete a conversation."""
    deleted = await repository.delete(conversation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )


@router.post("/{conversation_id}/messages", response_model=ConversationResponse)
async def add_message(
    conversation_id: UUID,
    message: MessageCreate,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Add a message to a conversation."""
    conversation = await repository.add_message(
        conversation_id=conversation_id,
        role=message.role,
        content=message.content,
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return ConversationResponse.model_validate(conversation)


@router.post("/{conversation_id}/chat", response_model=ChatResponse)
async def chat_with_claude(
    conversation_id: UUID,
    chat_request: ChatRequest,
    session: AsyncSession = Depends(get_session),
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """
    Chat with Claude using conversation history and memories.
    
    This endpoint:
    1. Retrieves relevant memories based on the message
    2. Adds them to the context
    3. Sends to Claude for response
    4. Stores the interaction in conversation history
    """
    # Check if Claude is available
    claude_service = ClaudeService()
    if not claude_service.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Claude API is not configured. Set ANTHROPIC_API_KEY to use this endpoint.",
        )

    # Get conversation
    conversation = await repository.get_by_id(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    if not conversation.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conversation is closed",
        )

    # Retrieve relevant memories if requested
    memory_context = []
    memories_used = 0

    if chat_request.use_memories:
        memory_service = MemoryService(session)
        relevant_memories = await memory_service.get_relevant_memories(
            query=chat_request.message,
            user_id=conversation.user_id,
            limit=chat_request.max_memories,
            min_similarity=chat_request.memory_threshold,
        )
        memory_context = [mem.content for mem, _ in relevant_memories]
        memories_used = len(memory_context)

    # Get assistant response
    try:
        response = await claude_service.chat_with_context(
            user_message=chat_request.message,
            conversation_history=conversation.messages,
            memory_context=memory_context,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Claude API error: {str(e)}",
        )

    # Store messages in conversation
    await repository.add_message(conversation_id, "user", chat_request.message)
    await repository.add_message(conversation_id, "assistant", response)

    return ChatResponse(
        message=response,
        conversation_id=conversation_id,
        memories_used=memories_used,
        model=claude_service.model,
    )


@router.post("/{conversation_id}/close", response_model=ConversationResponse)
async def close_conversation(
    conversation_id: UUID,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Close a conversation (mark as inactive)."""
    conversation = await repository.deactivate(conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return ConversationResponse.model_validate(conversation)


@router.get("/{conversation_id}/messages")
async def get_messages(
    conversation_id: UUID,
    limit: Optional[int] = None,
    repository: ConversationRepository = Depends(get_conversation_repository),
):
    """Get messages from a conversation."""
    messages = await repository.get_messages(conversation_id, limit)
    return {"messages": messages}
