"""
Context repository for database operations.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select, delete, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.context import Context
from app.schemas.context import ContextCreate, ContextUpdate


class ContextRepository:
    """Repository for Context database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def create(self, context_data: ContextCreate) -> Context:
        """Create a new context."""
        context = Context(
            conversation_id=context_data.conversation_id,
            context_type=context_data.context_type,
            content=context_data.content,
            extra_metadata=context_data.metadata,
            priority=context_data.priority,
            token_count=self._estimate_tokens(context_data.content),
            expires_at=context_data.expires_at,
        )

        self.session.add(context)
        await self.session.flush()
        await self.session.refresh(context)

        return context

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Estimate token count (rough approximation: ~4 chars per token)."""
        return len(text) // 4

    async def get_by_id(self, context_id: UUID) -> Optional[Context]:
        """Get a context by ID."""
        result = await self.session.execute(
            select(Context).where(Context.id == context_id)
        )
        return result.scalar_one_or_none()

    async def get_by_conversation(
        self,
        conversation_id: UUID,
        include_expired: bool = False,
    ) -> list[Context]:
        """Get all contexts for a conversation, ordered by priority."""
        query = select(Context).where(Context.conversation_id == conversation_id)

        if not include_expired:
            query = query.where(
                (Context.expires_at.is_(None)) |
                (Context.expires_at > datetime.utcnow())
            )

        query = query.order_by(desc(Context.priority))

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_type(
        self,
        conversation_id: UUID,
        context_type: str,
    ) -> list[Context]:
        """Get contexts of a specific type for a conversation."""
        result = await self.session.execute(
            select(Context)
            .where(
                Context.conversation_id == conversation_id,
                Context.context_type == context_type,
                (Context.expires_at.is_(None)) |
                (Context.expires_at > datetime.utcnow()),
            )
            .order_by(desc(Context.priority))
        )
        return list(result.scalars().all())

    async def update(
        self,
        context_id: UUID,
        context_data: ContextUpdate,
    ) -> Optional[Context]:
        """Update a context."""
        context = await self.get_by_id(context_id)
        if context is None:
            return None

        update_data = context_data.model_dump(exclude_unset=True, by_alias=True)
        for field, value in update_data.items():
            setattr(context, field, value)

        # Recalculate token count if content changed
        if "content" in update_data:
            context.token_count = self._estimate_tokens(context.content)

        await self.session.flush()
        await self.session.refresh(context)
        return context

    async def delete(self, context_id: UUID) -> bool:
        """Delete a context."""
        result = await self.session.execute(
            delete(Context).where(Context.id == context_id)
        )
        return result.rowcount > 0

    async def delete_by_conversation(self, conversation_id: UUID) -> int:
        """Delete all contexts for a conversation."""
        result = await self.session.execute(
            delete(Context).where(Context.conversation_id == conversation_id)
        )
        return result.rowcount

    async def delete_expired(self) -> int:
        """Delete all expired contexts."""
        result = await self.session.execute(
            delete(Context).where(
                Context.expires_at.isnot(None),
                Context.expires_at <= datetime.utcnow(),
            )
        )
        return result.rowcount

    async def get_total_tokens(self, conversation_id: UUID) -> int:
        """Get the total token count for all active contexts in a conversation."""
        contexts = await self.get_by_conversation(conversation_id)
        return sum(c.token_count for c in contexts)

    async def get_context_window(
        self,
        conversation_id: UUID,
        max_tokens: int = 4000,
    ) -> list[Context]:
        """
        Get contexts for a conversation within a token budget.
        Returns contexts in priority order until token limit is reached.
        """
        contexts = await self.get_by_conversation(conversation_id)
        
        selected = []
        total_tokens = 0
        
        for context in contexts:
            if total_tokens + context.token_count <= max_tokens:
                selected.append(context)
                total_tokens += context.token_count
            else:
                break
        
        return selected
