"""
User router for MemoryCore API.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserResponse, UserUpdate, UserWithApiKey

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserWithApiKey, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=UserWithApiKey, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new user.
    
    Returns the created user with the API key (shown only once).
    """
    repository = UserRepository(session)

    # Check if username already exists
    existing = await repository.get_by_username(user_data.username)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

    # Check if email already exists
    if user_data.email:
        existing = await repository.get_by_email(user_data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

    user, api_key = await repository.create(user_data)

    return UserWithApiKey(
        id=user.id,
        username=user.username,
        email=user.email,
        preferences=user.preferences,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        api_key=api_key,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Get a user by ID."""
    repository = UserRepository(session)
    user = await repository.get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.model_validate(user)


@router.get("", response_model=list[UserResponse])
@router.get("/", response_model=list[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    session: AsyncSession = Depends(get_session),
):
    """List all users with pagination."""
    repository = UserRepository(session)
    users = await repository.list_all(skip=skip, limit=limit, active_only=active_only)
    return [UserResponse.model_validate(u) for u in users]


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update a user."""
    repository = UserRepository(session)
    
    # Check if new username conflicts
    if user_data.username:
        existing = await repository.get_by_username(user_data.username)
        if existing and existing.id != user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already exists",
            )

    # Check if new email conflicts
    if user_data.email:
        existing = await repository.get_by_email(user_data.email)
        if existing and existing.id != user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

    user = await repository.update(user_id, user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.model_validate(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Delete a user and all associated data."""
    repository = UserRepository(session)
    deleted = await repository.delete(user_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )


@router.post("/{user_id}/regenerate-api-key")
async def regenerate_api_key(
    user_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """
    Regenerate the API key for a user.
    
    Returns the new API key (shown only once).
    """
    repository = UserRepository(session)
    api_key = await repository.regenerate_api_key(user_id)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return {"api_key": api_key}
