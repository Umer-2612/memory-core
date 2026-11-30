"""
Memory schemas for MemoryCore API.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class MemoryBase(BaseModel):
    """Base schema for Memory."""

    content: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The text content of the memory",
    )
    memory_type: str = Field(
        default="general",
        max_length=50,
        description="Type of memory: general, fact, episode, preference, instruction",
    )
    importance: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Importance score from 0.0 to 1.0",
    )
    metadata: dict = Field(
        default_factory=dict,
        # ORM objects expose this as extra_metadata; API payloads use metadata.
        validation_alias=AliasChoices("extra_metadata", "metadata"),
        description="Additional metadata as JSON",
    )

    @field_validator("memory_type")
    @classmethod
    def validate_memory_type(cls, v: str) -> str:
        """Validate memory type."""
        valid_types = {"general", "fact", "episode", "preference", "instruction", "summary"}
        if v.lower() not in valid_types:
            raise ValueError(f"Invalid memory type. Must be one of: {valid_types}")
        return v.lower()


class MemoryCreate(MemoryBase):
    """Schema for creating a new memory."""

    user_id: UUID = Field(..., description="ID of the user who owns this memory")
    conversation_id: Optional[UUID] = Field(
        default=None,
        description="Optional conversation ID to associate with",
    )


class MemoryUpdate(BaseModel):
    """Schema for updating a memory."""

    content: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=10000,
    )
    memory_type: Optional[str] = Field(default=None, max_length=50)
    importance: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    metadata: Optional[dict] = Field(default=None, serialization_alias="extra_metadata")

    @field_validator("memory_type")
    @classmethod
    def validate_memory_type(cls, v: Optional[str]) -> Optional[str]:
        """Validate memory type if provided."""
        if v is None:
            return v
        valid_types = {"general", "fact", "episode", "preference", "instruction", "summary"}
        if v.lower() not in valid_types:
            raise ValueError(f"Invalid memory type. Must be one of: {valid_types}")
        return v.lower()


class MemoryResponse(MemoryBase):
    """Schema for memory response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    conversation_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime
    accessed_at: Optional[datetime]
    access_count: int


class MemorySearch(BaseModel):
    """Schema for memory search request."""

    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Search query text",
    )
    user_id: UUID = Field(..., description="User ID to search memories for")
    limit: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of results",
    )
    memory_type: Optional[str] = Field(
        default=None,
        description="Filter by memory type",
    )
    min_similarity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum similarity threshold",
    )
    include_metadata: bool = Field(
        default=True,
        description="Whether to include metadata in results",
    )


class MemorySearchResult(BaseModel):
    """Schema for a single memory search result."""

    model_config = ConfigDict(from_attributes=True)

    memory: MemoryResponse
    similarity: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Cosine similarity score",
    )


class MemorySearchResponse(BaseModel):
    """Schema for memory search response."""

    query: str
    results: list[MemorySearchResult]
    total_count: int
