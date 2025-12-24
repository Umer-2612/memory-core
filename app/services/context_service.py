"""
Context service for managing conversation context.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.context_repository import ContextRepository
from app.schemas.context import ContextCreate, ContextResponse, ContextUpdate

logger = logging.getLogger(__name__)


class ContextService:
    """
    Service for managing conversation context.
    
    Handles context window management, prioritization, and token budgeting.
    """

    def __init__(self, session: AsyncSession):
        """Initialize the context service."""
        self.session = session
        self.repository = ContextRepository(session)

    async def create_context(
        self,
        context_data: ContextCreate,
    ) -> ContextResponse:
        """Create a new context."""
        context = await self.repository.create(context_data)
        return ContextResponse.model_validate(context)

    async def get_context(self, context_id: UUID) -> Optional[ContextResponse]:
        """Get a context by ID."""
        context = await self.repository.get_by_id(context_id)
        if context:
            return ContextResponse.model_validate(context)
        return None

    async def update_context(
        self,
        context_id: UUID,
        context_data: ContextUpdate,
    ) -> Optional[ContextResponse]:
        """Update a context."""
        context = await self.repository.update(context_id, context_data)
        if context:
            return ContextResponse.model_validate(context)
        return None

    async def delete_context(self, context_id: UUID) -> bool:
        """Delete a context."""
        return await self.repository.delete(context_id)

    async def get_conversation_contexts(
        self,
        conversation_id: UUID,
        include_expired: bool = False,
    ) -> list[ContextResponse]:
        """Get all contexts for a conversation."""
        contexts = await self.repository.get_by_conversation(
            conversation_id, include_expired
        )
        return [ContextResponse.model_validate(c) for c in contexts]

    async def build_context_window(
        self,
        conversation_id: UUID,
        max_tokens: int = 4000,
        include_types: Optional[list[str]] = None,
    ) -> list[ContextResponse]:
        """
        Build a context window within token budget.
        
        Args:
            conversation_id: Conversation ID
            max_tokens: Maximum tokens for context
            include_types: Optional list of context types to include
            
        Returns:
            List of contexts within token budget
        """
        contexts = await self.repository.get_context_window(
            conversation_id, max_tokens
        )

        if include_types:
            contexts = [c for c in contexts if c.context_type in include_types]

        return [ContextResponse.model_validate(c) for c in contexts]

    async def add_memory_context(
        self,
        conversation_id: UUID,
        memories: list[str],
        priority: int = 5,
        ttl_minutes: Optional[int] = None,
    ) -> ContextResponse:
        """
        Add retrieved memories as context.
        
        Args:
            conversation_id: Conversation ID
            memories: List of memory contents
            priority: Context priority
            ttl_minutes: Optional time-to-live in minutes
            
        Returns:
            Created context
        """
        content = "## Relevant Memories\n" + "\n".join(
            f"- {memory}" for memory in memories
        )

        expires_at = None
        if ttl_minutes:
            expires_at = datetime.utcnow() + timedelta(minutes=ttl_minutes)

        context_data = ContextCreate(
            conversation_id=conversation_id,
            context_type="retrieved_memories",
            content=content,
            priority=priority,
            expires_at=expires_at,
        )

        return await self.create_context(context_data)

    async def add_system_context(
        self,
        conversation_id: UUID,
        content: str,
        priority: int = 10,
    ) -> ContextResponse:
        """Add a system-level context."""
        context_data = ContextCreate(
            conversation_id=conversation_id,
            context_type="system",
            content=content,
            priority=priority,
        )
        return await self.create_context(context_data)

    async def add_user_info_context(
        self,
        conversation_id: UUID,
        user_info: dict,
        priority: int = 8,
    ) -> ContextResponse:
        """Add user information as context."""
        content = "## User Information\n"
        for key, value in user_info.items():
            content += f"- {key}: {value}\n"

        context_data = ContextCreate(
            conversation_id=conversation_id,
            context_type="user_info",
            content=content,
            priority=priority,
        )
        return await self.create_context(context_data)

    async def format_contexts_for_prompt(
        self,
        conversation_id: UUID,
        max_tokens: int = 4000,
    ) -> str:
        """
        Format all active contexts into a prompt string.
        
        Args:
            conversation_id: Conversation ID
            max_tokens: Maximum tokens
            
        Returns:
            Formatted context string
        """
        contexts = await self.build_context_window(conversation_id, max_tokens)
        
        if not contexts:
            return ""

        formatted = []
        for context in contexts:
            formatted.append(context.content)

        return "\n\n".join(formatted)

    async def cleanup_expired(self) -> int:
        """Clean up expired contexts."""
        return await self.repository.delete_expired()

    async def clear_conversation_contexts(
        self,
        conversation_id: UUID,
        keep_types: Optional[list[str]] = None,
    ) -> int:
        """
        Clear contexts for a conversation.
        
        Args:
            conversation_id: Conversation ID
            keep_types: Optional list of context types to keep
            
        Returns:
            Number of contexts deleted
        """
        if not keep_types:
            return await self.repository.delete_by_conversation(conversation_id)

        # Delete selectively
        contexts = await self.repository.get_by_conversation(
            conversation_id, include_expired=True
        )
        
        deleted = 0
        for context in contexts:
            if context.context_type not in keep_types:
                await self.repository.delete(context.id)
                deleted += 1

        return deleted

    async def get_context_stats(self, conversation_id: UUID) -> dict:
        """Get context statistics for a conversation."""
        contexts = await self.repository.get_by_conversation(
            conversation_id, include_expired=True
        )

        if not contexts:
            return {
                "total_count": 0,
                "active_count": 0,
                "expired_count": 0,
                "total_tokens": 0,
                "by_type": {},
            }

        now = datetime.utcnow()
        active = [c for c in contexts if c.expires_at is None or c.expires_at > now]
        expired = [c for c in contexts if c.expires_at and c.expires_at <= now]

        by_type = {}
        for c in active:
            by_type[c.context_type] = by_type.get(c.context_type, 0) + 1

        return {
            "total_count": len(contexts),
            "active_count": len(active),
            "expired_count": len(expired),
            "total_tokens": sum(c.token_count for c in active),
            "by_type": by_type,
        }
