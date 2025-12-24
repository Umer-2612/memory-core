"""
Conversation schemas for MemoryCore API.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MessageBase(BaseModel):
    """Base schema for a message."""

    role: str = Field(
        ...,
        pattern=r"^(user|assistant|system)$",
        description="Message role: user, assistant, or system",
    )
    content: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="Message content",
    )


class MessageCreate(MessageBase):
    """Schema for creating a new message."""

    pass


class MessageResponse(MessageBase):
    """Schema for message response."""

    timestamp: str = Field(..., description="ISO format timestamp")


class ConversationBase(BaseModel):
    """Base schema for Conversation."""

    title: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Optional title for the conversation",
    )


class ConversationCreate(ConversationBase):
    """Schema for creating a new conversation."""

    user_id: UUID = Field(..., description="ID of the user who owns this conversation")
    initial_message: Optional[str] = Field(
        default=None,
        max_length=50000,
        description="Optional initial user message",
    )


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation."""

    title: Optional[str] = Field(default=None, max_length=255)
    summary: Optional[str] = Field(default=None, max_length=5000)
    is_active: Optional[bool] = None


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    summary: Optional[str]
    messages: list[dict]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @property
    def message_count(self) -> int:
        """Return the number of messages."""
        return len(self.messages) if self.messages else 0


class ConversationListResponse(BaseModel):
    """Schema for conversation list response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: Optional[str]
    summary: Optional[str]
    message_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ChatRequest(BaseModel):
    """Schema for chat request (conversation with Claude)."""

    message: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="User message to send to Claude",
    )
    use_memories: bool = Field(
        default=True,
        description="Whether to include relevant memories in context",
    )
    max_memories: int = Field(
        default=5,
        ge=0,
        le=20,
        description="Maximum number of memories to include",
    )
    memory_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Minimum similarity for memory retrieval",
    )


class ChatResponse(BaseModel):
    """Schema for chat response."""

    message: str = Field(..., description="Assistant response")
    conversation_id: UUID = Field(..., description="Conversation ID")
    memories_used: int = Field(
        default=0,
        description="Number of memories included in context",
    )
    model: str = Field(..., description="Claude model used")
