"""
Conversation repository for database operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.schemas.conversation import ConversationCreate, ConversationUpdate


class ConversationRepository:
    """Repository for Conversation database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def create(self, conversation_data: ConversationCreate) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(
            title=conversation_data.title,
            user_id=conversation_data.user_id,
            messages=[],
        )

        # Add initial message if provided
        if conversation_data.initial_message:
            conversation.add_message("user", conversation_data.initial_message)

        self.session.add(conversation)
        await self.session.flush()
        await self.session.refresh(conversation)

        return conversation

    async def get_by_id(self, conversation_id: UUID) -> Optional[Conversation]:
        """Get a conversation by ID."""
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conversation_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        active_only: bool = False,
    ) -> list[Conversation]:
        """Get all conversations for a user."""
        query = select(Conversation).where(Conversation.user_id == user_id)

        if active_only:
            query = query.where(Conversation.is_active == True)

        query = query.order_by(desc(Conversation.updated_at)).offset(skip).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_active_by_user(self, user_id: UUID) -> list[Conversation]:
        """Get all active conversations for a user."""
        return await self.get_by_user(user_id, active_only=True)

    async def update(
        self,
        conversation_id: UUID,
        conversation_data: ConversationUpdate,
    ) -> Optional[Conversation]:
        """Update a conversation."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        update_data = conversation_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(conversation, field, value)

        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def add_message(
        self,
        conversation_id: UUID,
        role: str,
        content: str,
    ) -> Optional[Conversation]:
        """Add a message to a conversation."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        conversation.add_message(role, content)
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def update_summary(
        self,
        conversation_id: UUID,
        summary: str,
    ) -> Optional[Conversation]:
        """Update the conversation summary."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        conversation.summary = summary
        await self.session.flush()
        return conversation

    async def deactivate(self, conversation_id: UUID) -> Optional[Conversation]:
        """Mark a conversation as inactive."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        conversation.is_active = False
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def delete(self, conversation_id: UUID) -> bool:
        """Delete a conversation."""
        result = await self.session.execute(
            delete(Conversation).where(Conversation.id == conversation_id)
        )
        return result.rowcount > 0

    async def delete_by_user(self, user_id: UUID) -> int:
        """Delete all conversations for a user."""
        result = await self.session.execute(
            delete(Conversation).where(Conversation.user_id == user_id)
        )
        return result.rowcount

    async def get_messages(
        self,
        conversation_id: UUID,
        limit: Optional[int] = None,
    ) -> list[dict]:
        """Get messages from a conversation."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return []

        messages = conversation.messages or []
        if limit:
            return messages[-limit:]
        return messages

    async def clear_messages(self, conversation_id: UUID) -> Optional[Conversation]:
        """Clear all messages from a conversation."""
        conversation = await self.get_by_id(conversation_id)
        if conversation is None:
            return None

        conversation.messages = []
        await self.session.flush()
        return conversation
