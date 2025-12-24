"""
User schemas for MemoryCore API.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Base schema for User."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Unique username (alphanumeric, underscore, hyphen)",
    )
    email: Optional[EmailStr] = Field(
        default=None,
        description="User email address",
    )
    preferences: dict = Field(
        default_factory=dict,
        description="User preferences as JSON",
    )


class UserCreate(UserBase):
    """Schema for creating a new user."""

    pass


class UserUpdate(BaseModel):
    """Schema for updating a user."""

    username: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    email: Optional[EmailStr] = None
    preferences: Optional[dict] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    """Schema for user response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserWithApiKey(UserResponse):
    """Schema for user response including API key (only on creation)."""

    api_key: str = Field(
        ...,
        description="API key for authentication (only shown once on creation)",
    )
