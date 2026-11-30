"""
Tests for memory endpoints.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient


@pytest_asyncio.fixture
async def test_user(client: AsyncClient, sample_user_data):
    """Create a test user and return the response data."""
    response = await client.post("/users", json=sample_user_data)
    return response.json()


@pytest.mark.asyncio
async def test_create_memory(client: AsyncClient, test_user, sample_memory_data):
    """Test creating a new memory."""
    sample_memory_data["user_id"] = test_user["id"]
    
    response = await client.post("/memories", json=sample_memory_data)
    
    assert response.status_code == 201
    data = response.json()
    
    assert "id" in data
    assert data["content"] == sample_memory_data["content"]
    assert data["memory_type"] == sample_memory_data["memory_type"]
    assert data["importance"] == sample_memory_data["importance"]
    assert data["user_id"] == test_user["id"]


@pytest.mark.asyncio
async def test_get_memory(client: AsyncClient, test_user, sample_memory_data):
    """Test getting a memory by ID."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create memory
    create_response = await client.post("/memories", json=sample_memory_data)
    memory_id = create_response.json()["id"]
    
    # Get memory
    response = await client.get(f"/memories/{memory_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == memory_id
    assert data["content"] == sample_memory_data["content"]


@pytest.mark.asyncio
async def test_get_memory_not_found(client: AsyncClient):
    """Test getting a non-existent memory."""
    response = await client.get("/memories/00000000-0000-0000-0000-000000000000")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_memory(client: AsyncClient, test_user, sample_memory_data):
    """Test updating a memory."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create memory
    create_response = await client.post("/memories", json=sample_memory_data)
    memory_id = create_response.json()["id"]
    
    # Update memory
    update_data = {
        "content": "Updated: The user now prefers TypeScript.",
        "importance": 0.9,
    }
    response = await client.put(f"/memories/{memory_id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["content"] == update_data["content"]
    assert data["importance"] == update_data["importance"]


@pytest.mark.asyncio
async def test_delete_memory(client: AsyncClient, test_user, sample_memory_data):
    """Test deleting a memory."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create memory
    create_response = await client.post("/memories", json=sample_memory_data)
    memory_id = create_response.json()["id"]
    
    # Delete memory
    response = await client.delete(f"/memories/{memory_id}")
    
    assert response.status_code == 204
    
    # Verify deleted
    get_response = await client.get(f"/memories/{memory_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_get_user_memories(client: AsyncClient, test_user, sample_memory_data):
    """Test getting all memories for a user."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create multiple memories
    await client.post("/memories", json=sample_memory_data)
    
    sample_memory_data["content"] = "Another memory about Python."
    await client.post("/memories", json=sample_memory_data)
    
    # Get user memories
    response = await client.get(f"/memories/user/{test_user['id']}")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2


@pytest.mark.asyncio
async def test_get_user_memories_by_type(client: AsyncClient, test_user, sample_memory_data):
    """Test filtering memories by type."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create memories of different types
    await client.post("/memories", json=sample_memory_data)
    
    sample_memory_data["memory_type"] = "fact"
    sample_memory_data["content"] = "Python was created by Guido van Rossum."
    await client.post("/memories", json=sample_memory_data)
    
    # Get only preference memories
    response = await client.get(
        f"/memories/user/{test_user['id']}",
        params={"memory_type": "preference"},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["memory_type"] == "preference"


@pytest.mark.asyncio
async def test_get_memory_stats(client: AsyncClient, test_user, sample_memory_data):
    """Test getting memory statistics for a user."""
    sample_memory_data["user_id"] = test_user["id"]
    
    # Create some memories
    await client.post("/memories", json=sample_memory_data)
    
    sample_memory_data["memory_type"] = "fact"
    sample_memory_data["content"] = "A fact."
    await client.post("/memories", json=sample_memory_data)
    
    # Get stats
    response = await client.get(f"/memories/user/{test_user['id']}/stats")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["total_count"] == 2
    assert "by_type" in data
    assert "avg_importance" in data


@pytest.mark.asyncio
async def test_memory_validation(client: AsyncClient, test_user):
    """Test memory validation errors."""
    # Empty content
    invalid_data = {
        "content": "",
        "user_id": test_user["id"],
    }
    response = await client.post("/memories", json=invalid_data)
    assert response.status_code == 422
    
    # Invalid memory type
    invalid_data = {
        "content": "Some content",
        "memory_type": "invalid_type",
        "user_id": test_user["id"],
    }
    response = await client.post("/memories", json=invalid_data)
    assert response.status_code == 422
    
    # Importance out of range
    invalid_data = {
        "content": "Some content",
        "importance": 1.5,
        "user_id": test_user["id"],
    }
    response = await client.post("/memories", json=invalid_data)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_search_memories_ranks_relevant_memory_first(client: AsyncClient, test_user):
    """Semantic search returns the closest memory first."""
    for content in (
        "The user prefers Python for backend development.",
        "The user's cat is called Biscuit.",
    ):
        response = await client.post(
            "/memories",
            json={"content": content, "user_id": test_user["id"]},
        )
        assert response.status_code == 201

    response = await client.post(
        "/memories/search",
        json={
            "query": "Which programming language does the user like?",
            "user_id": test_user["id"],
            "min_similarity": 0.0,
        },
    )

    assert response.status_code == 200
    results = response.json()
    assert len(results) == 2
    assert "Python" in results[0]["memory"]["content"]
    assert results[0]["similarity"] >= results[1]["similarity"]
