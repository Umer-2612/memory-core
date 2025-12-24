"""
User repository for database operations.
"""

import hashlib
import secrets
from typing import Optional
from uuid import UUID

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


class UserRepository:
    """Repository for User database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    @staticmethod
    def _hash_api_key(api_key: str) -> str:
        """Hash an API key for storage."""
        return hashlib.sha256(api_key.encode()).hexdigest()

    @staticmethod
    def _generate_api_key() -> str:
        """Generate a new API key."""
        return f"mc_{secrets.token_urlsafe(32)}"

    async def create(self, user_data: UserCreate) -> tuple[User, str]:
        """
        Create a new user with generated API key.
        
        Returns:
            Tuple of (User, plaintext_api_key)
        """
        api_key = self._generate_api_key()
        api_key_hash = self._hash_api_key(api_key)

        user = User(
            username=user_data.username,
            email=user_data.email,
            preferences=user_data.preferences,
            api_key_hash=api_key_hash,
        )

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        return user, api_key

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        """Get a user by ID."""
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get a user by username."""
        result = await self.session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get a user by email."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_api_key(self, api_key: str) -> Optional[User]:
        """Get a user by API key."""
        api_key_hash = self._hash_api_key(api_key)
        result = await self.session.execute(
            select(User).where(
                User.api_key_hash == api_key_hash,
                User.is_active == True,
            )
        )
        return result.scalar_one_or_none()

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = True,
    ) -> list[User]:
        """List all users with pagination."""
        query = select(User)
        if active_only:
            query = query.where(User.is_active == True)
        query = query.offset(skip).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update(
        self,
        user_id: UUID,
        user_data: UserUpdate,
    ) -> Optional[User]:
        """Update a user."""
        user = await self.get_by_id(user_id)
        if user is None:
            return None

        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)

        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def delete(self, user_id: UUID) -> bool:
        """Delete a user."""
        result = await self.session.execute(
            delete(User).where(User.id == user_id)
        )
        return result.rowcount > 0

    async def regenerate_api_key(self, user_id: UUID) -> Optional[str]:
        """Regenerate API key for a user."""
        user = await self.get_by_id(user_id)
        if user is None:
            return None

        api_key = self._generate_api_key()
        user.api_key_hash = self._hash_api_key(api_key)

        await self.session.flush()
        return api_key

    async def validate_api_key(self, api_key: str) -> Optional[User]:
        """Validate an API key and return the user if valid."""
        return await self.get_by_api_key(api_key)
