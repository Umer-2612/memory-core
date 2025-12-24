"""
Memory service for business logic.
Orchestrates embedding generation and memory operations.
"""

import logging
from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import (
    MemoryCreate,
    MemoryResponse,
    MemorySearch,
    MemorySearchResult,
    MemoryUpdate,
)
from app.services.embedding_service import EmbeddingService, get_embedding_service

logger = logging.getLogger(__name__)


class MemoryService:
    """
    Service for memory operations.
    
    Handles business logic including:
    - Automatic embedding generation
    - Semantic search
    - Memory management
    """

    def __init__(
        self,
        session: AsyncSession,
        embedding_service: Optional[EmbeddingService] = None,
    ):
        """Initialize the memory service."""
        self.session = session
        self.repository = MemoryRepository(session)
        self.embedding_service = embedding_service or get_embedding_service()

    async def create_memory(
        self,
        memory_data: MemoryCreate,
        auto_embed: bool = True,
    ) -> MemoryResponse:
        """
        Create a new memory with automatic embedding generation.
        
        Args:
            memory_data: Memory creation data
            auto_embed: Whether to automatically generate embedding
            
        Returns:
            Created memory response
        """
        # Check user memory limit
        current_count = await self.repository.count_by_user(memory_data.user_id)
        if current_count >= settings.max_memories_per_user:
            raise ValueError(
                f"Memory limit reached ({settings.max_memories_per_user}). "
                "Delete some memories before creating new ones."
            )

        # Generate embedding if requested
        embedding = None
        if auto_embed:
            try:
                embedding = self.embedding_service.generate_embedding(memory_data.content)
                logger.debug(f"Generated embedding for memory: {len(embedding)} dimensions")
            except Exception as e:
                logger.warning(f"Failed to generate embedding: {e}")
                # Continue without embedding - can be added later

        memory = await self.repository.create(memory_data, embedding)
        return MemoryResponse.model_validate(memory)

    async def get_memory(self, memory_id: UUID) -> Optional[MemoryResponse]:
        """Get a memory by ID."""
        memory = await self.repository.get_by_id(memory_id)
        if memory:
            return MemoryResponse.model_validate(memory)
        return None

    async def update_memory(
        self,
        memory_id: UUID,
        memory_data: MemoryUpdate,
        regenerate_embedding: bool = True,
    ) -> Optional[MemoryResponse]:
        """
        Update a memory.
        
        Args:
            memory_id: ID of memory to update
            memory_data: Update data
            regenerate_embedding: Regenerate embedding if content changed
            
        Returns:
            Updated memory response
        """
        # Generate new embedding if content is being updated
        embedding = None
        if regenerate_embedding and memory_data.content:
            try:
                embedding = self.embedding_service.generate_embedding(memory_data.content)
            except Exception as e:
                logger.warning(f"Failed to regenerate embedding: {e}")

        memory = await self.repository.update(memory_id, memory_data, embedding)
        if memory:
            return MemoryResponse.model_validate(memory)
        return None

    async def delete_memory(self, memory_id: UUID) -> bool:
        """Delete a memory."""
        return await self.repository.delete(memory_id)

    async def search_memories(
        self,
        search_params: MemorySearch,
    ) -> list[MemorySearchResult]:
        """
        Search for similar memories using semantic search.
        
        Args:
            search_params: Search parameters
            
        Returns:
            List of memory search results with similarity scores
        """
        # Generate query embedding
        try:
            query_embedding = self.embedding_service.generate_embedding(search_params.query)
        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise ValueError(f"Failed to process search query: {e}")

        # Search for similar memories
        results = await self.repository.search_similar(
            embedding=query_embedding,
            user_id=search_params.user_id,
            limit=search_params.limit,
            min_similarity=search_params.min_similarity,
            memory_type=search_params.memory_type,
        )

        # Convert to response objects
        return [
            MemorySearchResult(
                memory=MemoryResponse.model_validate(memory),
                similarity=similarity,
            )
            for memory, similarity in results
        ]

    async def get_user_memories(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        memory_type: Optional[str] = None,
    ) -> list[MemoryResponse]:
        """Get all memories for a user."""
        memories = await self.repository.get_by_user(
            user_id, skip, limit, memory_type
        )
        return [MemoryResponse.model_validate(m) for m in memories]

    async def get_conversation_memories(
        self,
        conversation_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[MemoryResponse]:
        """Get all memories for a conversation."""
        memories = await self.repository.get_by_conversation(
            conversation_id, skip, limit
        )
        return [MemoryResponse.model_validate(m) for m in memories]

    async def get_relevant_memories(
        self,
        query: str,
        user_id: UUID,
        limit: int = 5,
        min_similarity: float = 0.6,
    ) -> list[tuple[MemoryResponse, float]]:
        """
        Get memories relevant to a query.
        
        Convenience method for chat context building.
        
        Args:
            query: Query text
            user_id: User ID
            limit: Max memories to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of (memory, similarity) tuples
        """
        search_params = MemorySearch(
            query=query,
            user_id=user_id,
            limit=limit,
            min_similarity=min_similarity,
        )

        results = await self.search_memories(search_params)
        return [
            (result.memory, result.similarity)
            for result in results
        ]

    async def regenerate_embeddings(
        self,
        user_id: UUID,
        batch_size: int = 32,
    ) -> int:
        """
        Regenerate embeddings for all user memories.
        
        Useful when changing embedding models.
        
        Args:
            user_id: User ID
            batch_size: Number of memories to process at once
            
        Returns:
            Number of memories updated
        """
        memories = await self.repository.get_by_user(user_id, limit=10000)
        
        updated_count = 0
        for i in range(0, len(memories), batch_size):
            batch = memories[i:i + batch_size]
            contents = [m.content for m in batch]
            
            try:
                embeddings = self.embedding_service.generate_embeddings(contents)
                
                for memory, embedding in zip(batch, embeddings):
                    await self.repository.update_embedding(memory.id, embedding)
                    updated_count += 1
                    
            except Exception as e:
                logger.error(f"Failed to regenerate embeddings for batch: {e}")
                continue

        return updated_count

    async def get_memory_stats(self, user_id: UUID) -> dict:
        """Get memory statistics for a user."""
        memories = await self.repository.get_by_user(user_id, limit=10000)
        
        if not memories:
            return {
                "total_count": 0,
                "by_type": {},
                "avg_importance": 0.0,
                "with_embeddings": 0,
            }

        by_type = {}
        for m in memories:
            by_type[m.memory_type] = by_type.get(m.memory_type, 0) + 1

        return {
            "total_count": len(memories),
            "by_type": by_type,
            "avg_importance": sum(m.importance for m in memories) / len(memories),
            "with_embeddings": sum(1 for m in memories if m.embedding is not None),
        }
