"""
Memory repository for database operations with vector search.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import select, update, delete, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.memory import Memory
from app.schemas.memory import MemoryCreate, MemoryUpdate


class MemoryRepository:
    """Repository for Memory database operations with vector similarity search."""

    def __init__(self, session: AsyncSession):
        """Initialize with database session."""
        self.session = session

    async def create(
        self,
        memory_data: MemoryCreate,
        embedding: Optional[list[float]] = None,
    ) -> Memory:
        """
        Create a new memory with optional embedding.
        
        Args:
            memory_data: Memory creation data
            embedding: Optional pre-computed embedding vector
            
        Returns:
            Created Memory object
        """
        memory = Memory(
            content=memory_data.content,
            memory_type=memory_data.memory_type,
            importance=memory_data.importance,
            extra_metadata=memory_data.metadata,
            user_id=memory_data.user_id,
            conversation_id=memory_data.conversation_id,
            embedding=embedding,
        )

        self.session.add(memory)
        await self.session.flush()
        await self.session.refresh(memory)

        return memory

    async def get_by_id(self, memory_id: UUID) -> Optional[Memory]:
        """Get a memory by ID."""
        result = await self.session.execute(
            select(Memory).where(Memory.id == memory_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        memory_type: Optional[str] = None,
    ) -> list[Memory]:
        """Get all memories for a user with optional filtering."""
        query = select(Memory).where(Memory.user_id == user_id)

        if memory_type:
            query = query.where(Memory.memory_type == memory_type)

        query = query.order_by(desc(Memory.created_at)).offset(skip).limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_conversation(
        self,
        conversation_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Memory]:
        """Get all memories for a conversation."""
        result = await self.session.execute(
            select(Memory)
            .where(Memory.conversation_id == conversation_id)
            .order_by(desc(Memory.created_at))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def search_similar(
        self,
        embedding: list[float],
        user_id: UUID,
        limit: int = 10,
        min_similarity: float = 0.5,
        memory_type: Optional[str] = None,
    ) -> list[tuple[Memory, float]]:
        """
        Search for similar memories using cosine similarity.
        
        Args:
            embedding: Query embedding vector
            user_id: User ID to search within
            limit: Maximum results to return
            min_similarity: Minimum similarity threshold (0-1)
            memory_type: Optional memory type filter
            
        Returns:
            List of (Memory, similarity_score) tuples
        """
        # Calculate cosine distance (pgvector uses distance, so 1 - distance = similarity)
        # Using <=> operator for cosine distance
        similarity = 1 - Memory.embedding.cosine_distance(embedding)

        query = (
            select(Memory, similarity.label("similarity"))
            .where(
                Memory.user_id == user_id,
                Memory.embedding.isnot(None),
            )
            .having(similarity >= min_similarity)
            .order_by(desc(similarity))
            .limit(limit)
        )

        if memory_type:
            query = query.where(Memory.memory_type == memory_type)

        result = await self.session.execute(query)
        rows = result.all()

        # Update access tracking
        for memory, _ in rows:
            memory.accessed_at = datetime.utcnow()
            memory.access_count += 1

        return [(row[0], float(row[1])) for row in rows]

    async def update(
        self,
        memory_id: UUID,
        memory_data: MemoryUpdate,
        embedding: Optional[list[float]] = None,
    ) -> Optional[Memory]:
        """Update a memory."""
        memory = await self.get_by_id(memory_id)
        if memory is None:
            return None

        update_data = memory_data.model_dump(exclude_unset=True, by_alias=True)
        for field, value in update_data.items():
            setattr(memory, field, value)

        if embedding is not None:
            memory.embedding = embedding

        await self.session.flush()
        await self.session.refresh(memory)
        return memory

    async def update_embedding(
        self,
        memory_id: UUID,
        embedding: list[float],
    ) -> Optional[Memory]:
        """Update only the embedding of a memory."""
        memory = await self.get_by_id(memory_id)
        if memory is None:
            return None

        memory.embedding = embedding
        await self.session.flush()
        return memory

    async def delete(self, memory_id: UUID) -> bool:
        """Delete a memory."""
        result = await self.session.execute(
            delete(Memory).where(Memory.id == memory_id)
        )
        return result.rowcount > 0

    async def delete_by_user(self, user_id: UUID) -> int:
        """Delete all memories for a user."""
        result = await self.session.execute(
            delete(Memory).where(Memory.user_id == user_id)
        )
        return result.rowcount

    async def count_by_user(self, user_id: UUID) -> int:
        """Count memories for a user."""
        result = await self.session.execute(
            select(func.count(Memory.id)).where(Memory.user_id == user_id)
        )
        return result.scalar_one()

    async def get_recent(
        self,
        user_id: UUID,
        limit: int = 10,
    ) -> list[Memory]:
        """Get the most recently accessed memories."""
        result = await self.session.execute(
            select(Memory)
            .where(Memory.user_id == user_id)
            .order_by(desc(Memory.accessed_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_important(
        self,
        user_id: UUID,
        min_importance: float = 0.7,
        limit: int = 10,
    ) -> list[Memory]:
        """Get the most important memories."""
        result = await self.session.execute(
            select(Memory)
            .where(
                Memory.user_id == user_id,
                Memory.importance >= min_importance,
            )
            .order_by(desc(Memory.importance))
            .limit(limit)
        )
        return list(result.scalars().all())
