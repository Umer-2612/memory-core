# 🧠 MemoryCore

**A production-ready FastAPI AI memory system with semantic search capabilities.**

MemoryCore enables AI systems to store, retrieve, and search memories using vector embeddings. It provides persistent memory for AI assistants, allowing them to remember context across conversations.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688.svg)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## ✨ Features

- **🔍 Semantic Search**: Find memories using natural language queries with vector similarity
- **💾 Persistent Storage**: PostgreSQL with pgvector for reliable vector storage
- **🤖 Claude Integration**: Chat with Claude using memory-aware context (optional)
- **🆓 Free Embeddings**: Uses sentence-transformers locally - no API costs
- **🔒 Multi-User**: API key authentication with user isolation
- **📊 Rich API**: RESTful endpoints with OpenAPI documentation
- **🐳 Docker Ready**: One-command deployment with Docker Compose

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer                                │
│  ┌──────────┐ ┌──────────────┐ ┌────────┐ ┌────────┐           │
│  │ Memory   │ │ Conversation │ │ User   │ │ Health │           │
│  │ Router   │ │ Router       │ │ Router │ │ Router │           │
│  └────┬─────┘ └──────┬───────┘ └───┬────┘ └────────┘           │
├───────┼──────────────┼─────────────┼────────────────────────────┤
│       │              │             │    Service Layer           │
│  ┌────┴─────┐ ┌──────┴──────┐ ┌────┴────┐ ┌───────────────┐    │
│  │ Memory   │ │ Claude      │ │ Context │ │ Embedding     │    │
│  │ Service  ├─┤ Service     │ │ Service │ │ Service       │    │
│  └────┬─────┘ └─────────────┘ └────┬────┘ └───────────────┘    │
├───────┼────────────────────────────┼────────────────────────────┤
│       │                            │    Repository Layer        │
│  ┌────┴─────────┐ ┌───────────────┴┐ ┌──────────────────────┐  │
│  │ Memory      │ │ Conversation   │ │ User/Context         │  │
│  │ Repository  │ │ Repository     │ │ Repositories         │  │
│  └──────┬──────┘ └───────┬────────┘ └──────────┬───────────┘  │
├─────────┴────────────────┴─────────────────────┴────────────────┤
│                    PostgreSQL + pgvector                         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- (Optional) Anthropic API key for Claude integration

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd memorycore

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your settings
# IMPORTANT: Add your Anthropic API key if you want Claude integration
```

### 3. Run with Docker

```bash
# Start all services
docker-compose -f docker/docker-compose.yml up

# Or run in background
docker-compose -f docker/docker-compose.yml up -d
```

### 4. Access the API

- **API Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

---

## 📖 API Reference

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/users` | Create a new user |
| GET | `/users/{id}` | Get user by ID |
| GET | `/users` | List all users |
| PUT | `/users/{id}` | Update user |
| DELETE | `/users/{id}` | Delete user |
| POST | `/users/{id}/regenerate-api-key` | Regenerate API key |

### Memories

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/memories` | Create a memory |
| GET | `/memories/{id}` | Get memory by ID |
| POST | `/memories/search` | Semantic search |
| PUT | `/memories/{id}` | Update memory |
| DELETE | `/memories/{id}` | Delete memory |
| GET | `/memories/user/{user_id}` | List user's memories |
| GET | `/memories/user/{user_id}/stats` | Get memory statistics |

### Conversations

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/conversations` | Start conversation |
| GET | `/conversations/{id}` | Get conversation |
| POST | `/conversations/{id}/messages` | Add message |
| POST | `/conversations/{id}/chat` | Chat with Claude |
| POST | `/conversations/{id}/close` | Close conversation |
| DELETE | `/conversations/{id}` | Delete conversation |

### Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Basic health check |
| GET | `/health/db` | Database connectivity |
| GET | `/health/embeddings` | Embedding service status |
| GET | `/health/ready` | Kubernetes readiness probe |
| GET | `/health/live` | Kubernetes liveness probe |

---

## 💡 Usage Examples

### Create a User

```bash
curl -X POST "http://localhost:8000/users" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alice",
    "email": "alice@example.com",
    "preferences": {"theme": "dark"}
  }'
```

Response:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "alice",
  "email": "alice@example.com",
  "preferences": {"theme": "dark"},
  "is_active": true,
  "api_key": "mc_abc123..."
}
```

### Store a Memory

```bash
curl -X POST "http://localhost:8000/memories" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Alice prefers Python for backend development and uses VS Code as her editor",
    "memory_type": "preference",
    "importance": 0.8,
    "user_id": "550e8400-e29b-41d4-a716-446655440000"
  }'
```

### Search Memories

```bash
curl -X POST "http://localhost:8000/memories/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What programming language does the user like?",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "limit": 5,
    "min_similarity": 0.6
  }'
```

### Chat with Claude (requires API key)

```bash
curl -X POST "http://localhost:8000/conversations/{conversation_id}/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What code editor should I recommend for this user?",
    "use_memories": true,
    "max_memories": 5
  }'
```

---

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | PostgreSQL connection string |
| `API_HOST` | `0.0.0.0` | API host address |
| `API_PORT` | `8000` | API port |
| `API_DEBUG` | `false` | Enable debug mode |
| `SECRET_KEY` | - | JWT secret key |
| `ANTHROPIC_API_KEY` | - | Anthropic API key (optional) |
| `CLAUDE_MODEL` | `claude-3-sonnet-20240229` | Claude model to use |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence transformer model |
| `EMBEDDING_DIMENSION` | `384` | Embedding vector dimension |
| `MAX_MEMORIES_PER_USER` | `10000` | Memory limit per user |
| `SIMILARITY_THRESHOLD` | `0.7` | Default search threshold |

### Memory Types

| Type | Description |
|------|-------------|
| `general` | General information |
| `fact` | Factual information |
| `episode` | Specific events or interactions |
| `preference` | User preferences |
| `instruction` | Instructions or rules |
| `summary` | Summarized information |

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html

# Run specific test file
pytest tests/test_memory.py -v
```

---

## 🐳 Docker Commands

```bash
# Build the image
docker-compose -f docker/docker-compose.yml build

# Start services
docker-compose -f docker/docker-compose.yml up -d

# View logs
docker-compose -f docker/docker-compose.yml logs -f api

# Stop services
docker-compose -f docker/docker-compose.yml down

# Remove volumes (WARNING: deletes data)
docker-compose -f docker/docker-compose.yml down -v
```

---

## 📁 Project Structure

```
memorycore/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration management
│   ├── database.py          # Database connection
│   ├── models/              # SQLAlchemy models
│   │   ├── memory.py
│   │   ├── conversation.py
│   │   ├── user.py
│   │   └── context.py
│   ├── schemas/             # Pydantic schemas
│   │   ├── memory.py
│   │   ├── conversation.py
│   │   ├── user.py
│   │   └── context.py
│   ├── repositories/        # Database operations
│   │   ├── memory_repository.py
│   │   ├── conversation_repository.py
│   │   ├── user_repository.py
│   │   └── context_repository.py
│   ├── services/            # Business logic
│   │   ├── embedding_service.py
│   │   ├── memory_service.py
│   │   ├── claude_service.py
│   │   └── context_service.py
│   └── routers/             # API endpoints
│       ├── memory.py
│       ├── conversation.py
│       ├── user.py
│       └── health.py
├── docker/
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── init-db.sql
├── tests/
│   ├── conftest.py
│   ├── test_user.py
│   ├── test_memory.py
│   └── test_conversation.py
├── .env.example
├── .gitignore
├── .dockerignore
├── requirements.txt
└── README.md
```

---

## 🔑 Key Design Decisions

1. **Free Local Embeddings**: Uses `sentence-transformers/all-MiniLM-L6-v2` for embeddings - completely free and runs locally with no API costs.

2. **384-Dimensional Vectors**: MiniLM produces 384-dim vectors (vs 1536 for OpenAI). This is sufficient for most use cases and more efficient for storage/search.

3. **Optional Claude Integration**: The system works without an Anthropic API key. Memory storage and search are fully functional. Claude is only needed for the `/chat` endpoint.

4. **Clean Architecture**: Separated into layers (routers → services → repositories → database) for maintainability and testability.

5. **Async First**: Built with async/await throughout for high performance.

---

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [pgvector](https://github.com/pgvector/pgvector) - Vector similarity search for PostgreSQL
- [sentence-transformers](https://www.sbert.net/) - State-of-the-art embeddings
- [Anthropic](https://www.anthropic.com/) - Claude AI
