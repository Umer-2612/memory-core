"""
Tests for conversation endpoints.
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
async def test_create_conversation(client: AsyncClient, test_user, sample_conversation_data):
    """Test creating a new conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    response = await client.post("/conversations", json=sample_conversation_data)
    
    assert response.status_code == 201
    data = response.json()
    
    assert "id" in data
    assert data["title"] == sample_conversation_data["title"]
    assert data["user_id"] == test_user["id"]
    assert data["is_active"] is True
    assert len(data["messages"]) == 1  # Initial message


@pytest.mark.asyncio
async def test_create_conversation_without_initial_message(client: AsyncClient, test_user):
    """Test creating a conversation without an initial message."""
    conversation_data = {
        "user_id": test_user["id"],
        "title": "Empty Conversation",
    }
    
    response = await client.post("/conversations", json=conversation_data)
    
    assert response.status_code == 201
    data = response.json()
    assert len(data["messages"]) == 0


@pytest.mark.asyncio
async def test_get_conversation(client: AsyncClient, test_user, sample_conversation_data):
    """Test getting a conversation by ID."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Get conversation
    response = await client.get(f"/conversations/{conversation_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == conversation_id
    assert data["title"] == sample_conversation_data["title"]


@pytest.mark.asyncio
async def test_get_conversation_not_found(client: AsyncClient):
    """Test getting a non-existent conversation."""
    response = await client.get("/conversations/00000000-0000-0000-0000-000000000000")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_user_conversations(client: AsyncClient, test_user, sample_conversation_data):
    """Test listing conversations for a user."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversations
    await client.post("/conversations", json=sample_conversation_data)
    
    sample_conversation_data["title"] = "Second Conversation"
    await client.post("/conversations", json=sample_conversation_data)
    
    # List conversations
    response = await client.get(f"/conversations/user/{test_user['id']}")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_add_message(client: AsyncClient, test_user, sample_conversation_data):
    """Test adding a message to a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Add message
    message_data = {
        "role": "assistant",
        "content": "Hello! How can I help you today?",
    }
    response = await client.post(
        f"/conversations/{conversation_id}/messages",
        json=message_data,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) == 2  # Initial + new message


@pytest.mark.asyncio
async def test_update_conversation(client: AsyncClient, test_user, sample_conversation_data):
    """Test updating a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Update conversation
    update_data = {
        "title": "Updated Title",
        "summary": "A summary of the conversation.",
    }
    response = await client.put(f"/conversations/{conversation_id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == update_data["title"]
    assert data["summary"] == update_data["summary"]


@pytest.mark.asyncio
async def test_close_conversation(client: AsyncClient, test_user, sample_conversation_data):
    """Test closing a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Close conversation
    response = await client.post(f"/conversations/{conversation_id}/close")
    
    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False


@pytest.mark.asyncio
async def test_delete_conversation(client: AsyncClient, test_user, sample_conversation_data):
    """Test deleting a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Delete conversation
    response = await client.delete(f"/conversations/{conversation_id}")
    
    assert response.status_code == 204
    
    # Verify deleted
    get_response = await client.get(f"/conversations/{conversation_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_get_messages(client: AsyncClient, test_user, sample_conversation_data):
    """Test getting messages from a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation with messages
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Add more messages
    await client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "assistant", "content": "Response 1"},
    )
    await client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "Follow up"},
    )
    
    # Get messages
    response = await client.get(f"/conversations/{conversation_id}/messages")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) == 3


@pytest.mark.asyncio
async def test_get_messages_with_limit(client: AsyncClient, test_user, sample_conversation_data):
    """Test getting limited messages from a conversation."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversation with messages
    create_response = await client.post("/conversations", json=sample_conversation_data)
    conversation_id = create_response.json()["id"]
    
    # Add messages
    for i in range(5):
        await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"role": "user", "content": f"Message {i}"},
        )
    
    # Get last 3 messages
    response = await client.get(
        f"/conversations/{conversation_id}/messages",
        params={"limit": 3},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["messages"]) == 3


@pytest.mark.asyncio
async def test_list_active_conversations_only(client: AsyncClient, test_user, sample_conversation_data):
    """Test listing only active conversations."""
    sample_conversation_data["user_id"] = test_user["id"]
    
    # Create conversations
    response1 = await client.post("/conversations", json=sample_conversation_data)
    conv_id1 = response1.json()["id"]
    
    sample_conversation_data["title"] = "Second"
    await client.post("/conversations", json=sample_conversation_data)
    
    # Close first conversation
    await client.post(f"/conversations/{conv_id1}/close")
    
    # List only active
    response = await client.get(
        f"/conversations/user/{test_user['id']}",
        params={"active_only": True},
    )
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["is_active"] is True
