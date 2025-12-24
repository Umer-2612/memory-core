"""
Tests for user endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_user(client: AsyncClient, sample_user_data):
    """Test creating a new user."""
    response = await client.post("/users", json=sample_user_data)
    
    assert response.status_code == 201
    data = response.json()
    
    assert "id" in data
    assert data["username"] == sample_user_data["username"]
    assert data["email"] == sample_user_data["email"]
    assert "api_key" in data
    assert data["api_key"].startswith("mc_")


@pytest.mark.asyncio
async def test_create_user_duplicate_username(client: AsyncClient, sample_user_data):
    """Test that duplicate usernames are rejected."""
    # Create first user
    await client.post("/users", json=sample_user_data)
    
    # Try to create with same username
    response = await client.post("/users", json=sample_user_data)
    
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_user(client: AsyncClient, sample_user_data):
    """Test getting a user by ID."""
    # Create user
    create_response = await client.post("/users", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Get user
    response = await client.get(f"/users/{user_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == user_id
    assert data["username"] == sample_user_data["username"]


@pytest.mark.asyncio
async def test_get_user_not_found(client: AsyncClient):
    """Test getting a non-existent user."""
    response = await client.get("/users/00000000-0000-0000-0000-000000000000")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_users(client: AsyncClient, sample_user_data):
    """Test listing users."""
    # Create a user
    await client.post("/users", json=sample_user_data)
    
    # List users
    response = await client.get("/users")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_update_user(client: AsyncClient, sample_user_data):
    """Test updating a user."""
    # Create user
    create_response = await client.post("/users", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Update user
    update_data = {"preferences": {"theme": "light", "language": "en"}}
    response = await client.put(f"/users/{user_id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["preferences"]["theme"] == "light"
    assert data["preferences"]["language"] == "en"


@pytest.mark.asyncio
async def test_delete_user(client: AsyncClient, sample_user_data):
    """Test deleting a user."""
    # Create user
    create_response = await client.post("/users", json=sample_user_data)
    user_id = create_response.json()["id"]
    
    # Delete user
    response = await client.delete(f"/users/{user_id}")
    
    assert response.status_code == 204
    
    # Verify deleted
    get_response = await client.get(f"/users/{user_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_regenerate_api_key(client: AsyncClient, sample_user_data):
    """Test regenerating a user's API key."""
    # Create user
    create_response = await client.post("/users", json=sample_user_data)
    user_id = create_response.json()["id"]
    original_key = create_response.json()["api_key"]
    
    # Regenerate API key
    response = await client.post(f"/users/{user_id}/regenerate-api-key")
    
    assert response.status_code == 200
    new_key = response.json()["api_key"]
    assert new_key != original_key
    assert new_key.startswith("mc_")
