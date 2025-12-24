"""
Memory router for MemoryCore API.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.schemas.memory import (
    MemoryCreate,
    MemoryResponse,
    MemorySearch,
    MemorySearchResult,
    MemoryUpdate,
)
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memories", tags=["Memories"])


def get_memory_service(session: AsyncSession = Depends(get_session)) -> MemoryService:
    """Dependency for memory service."""
    return MemoryService(session)


@router.post("", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def create_memory(
    memory_data: MemoryCreate,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """
    Create a new memory.
    
    Automatically generates an embedding for semantic search.
    """
    try:
        return await memory_service.create_memory(memory_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    memory_id: UUID,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Get a memory by ID."""
    memory = await memory_service.get_memory(memory_id)
    if not memory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found",
        )
    return memory


@router.put("/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    memory_id: UUID,
    memory_data: MemoryUpdate,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """
    Update a memory.
    
    Regenerates embedding if content is updated.
    """
    memory = await memory_service.update_memory(memory_id, memory_data)
    if not memory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found",
        )
    return memory


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: UUID,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Delete a memory."""
    deleted = await memory_service.delete_memory(memory_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found",
        )


@router.post("/search", response_model=list[MemorySearchResult])
async def search_memories(
    search_params: MemorySearch,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """
    Search for similar memories using semantic search.
    
    Uses vector similarity to find memories related to the query.
    """
    try:
        return await memory_service.search_memories(search_params)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/user/{user_id}", response_model=list[MemoryResponse])
async def get_user_memories(
    user_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    memory_type: Optional[str] = None,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Get all memories for a user."""
    return await memory_service.get_user_memories(
        user_id=user_id,
        skip=skip,
        limit=limit,
        memory_type=memory_type,
    )


@router.get("/conversation/{conversation_id}", response_model=list[MemoryResponse])
async def get_conversation_memories(
    conversation_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Get all memories for a conversation."""
    return await memory_service.get_conversation_memories(
        conversation_id=conversation_id,
        skip=skip,
        limit=limit,
    )


@router.get("/user/{user_id}/stats")
async def get_memory_stats(
    user_id: UUID,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """Get memory statistics for a user."""
    return await memory_service.get_memory_stats(user_id)


@router.post("/user/{user_id}/regenerate-embeddings")
async def regenerate_user_embeddings(
    user_id: UUID,
    memory_service: MemoryService = Depends(get_memory_service),
):
    """
    Regenerate embeddings for all user memories.
    
    Useful when changing embedding models.
    """
    updated_count = await memory_service.regenerate_embeddings(user_id)
    return {"updated_count": updated_count}
