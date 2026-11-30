"""
Context schemas for MemoryCore API.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class ContextBase(BaseModel):
    """Base schema for Context."""

    context_type: str = Field(
        default="general",
        max_length=50,
        description="Type of context: system, user_info, retrieved_memories, general",
    )
    content: str = Field(
        ...,
        min_length=1,
        max_length=50000,
        description="The context content",
    )
    metadata: dict = Field(
        default_factory=dict,
        # ORM objects expose this as extra_metadata; API payloads use metadata.
        validation_alias=AliasChoices("extra_metadata", "metadata"),
        description="Additional metadata as JSON",
    )
    priority: int = Field(
        default=0,
        ge=-100,
        le=100,
        description="Priority for context ordering (higher = more important)",
    )

    @field_validator("context_type")
    @classmethod
    def validate_context_type(cls, v: str) -> str:
        """Validate context type."""
        valid_types = {"system", "user_info", "retrieved_memories", "general", "instruction"}
        if v.lower() not in valid_types:
            raise ValueError(f"Invalid context type. Must be one of: {valid_types}")
        return v.lower()


class ContextCreate(ContextBase):
    """Schema for creating a new context."""

    conversation_id: UUID = Field(
        ...,
        description="ID of the conversation this context belongs to",
    )
    expires_at: Optional[datetime] = Field(
        default=None,
        description="Optional expiration timestamp",
    )


class ContextUpdate(BaseModel):
    """Schema for updating a context."""

    content: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50000,
    )
    metadata: Optional[dict] = Field(default=None, serialization_alias="extra_metadata")
    priority: Optional[int] = Field(default=None, ge=-100, le=100)
    expires_at: Optional[datetime] = None


class ContextResponse(ContextBase):
    """Schema for context response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    token_count: int
    created_at: datetime
    expires_at: Optional[datetime]

    @property
    def is_expired(self) -> bool:
        """Check if context has expired."""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
