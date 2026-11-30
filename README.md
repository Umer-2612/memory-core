# MemoryCore

MemoryCore is a FastAPI service that stores text "memories" for users and finds them again by meaning. Each memory is embedded locally with sentence-transformers (`all-MiniLM-L6-v2`, 384 dimensions) and stored in PostgreSQL with pgvector. Search embeds the query and ranks memories by cosine similarity.

It also keeps simple conversation histories, and it has an optional chat endpoint that pulls relevant memories into a prompt for Claude.

## Architecture

```
routers/       HTTP endpoints: users, memories, conversations, health
services/      memory logic, embeddings, Claude client
repositories/  SQLAlchemy queries, one per model
models/        SQLAlchemy models (users, memories, conversations, contexts)
schemas/       Pydantic request and response models
```

Requests go router → service → repository → PostgreSQL. Everything is async (SQLAlchemy with asyncpg). The embedding model loads on startup and runs in-process on the CPU, so there is no external embedding API and no per-call cost.

Tables are created with `Base.metadata.create_all` when the app starts. There are no migrations yet.

## Running it

You need Docker. The compose file starts the API and a `pgvector/pgvector:pg16` database.

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

The first start downloads the embedding model (about 90 MB) into the `model-cache` volume. When `/health/ready` reports `"embeddings": true`, the API is ready:

```bash
curl localhost:8000/health/ready
```

Interactive API docs are at http://localhost:8000/docs.

The compose file publishes the API on port 8000 and Postgres on 5432. Set `API_PORT` or `DB_PORT` if those are taken. To use the chat endpoint, set `ANTHROPIC_API_KEY` before starting.

To stop it, and to also delete the database and model cache:

```bash
docker compose -f docker/docker-compose.yml down      # stop
docker compose -f docker/docker-compose.yml down -v   # stop and delete volumes
```

### Running without Docker

Use Python 3.11 and a PostgreSQL instance with the `vector` extension available.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set DATABASE_URL
uvicorn app.main:app --reload
```

## Example

```bash
# Create a user (the response includes the user id)
curl -X POST localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "email": "alice@example.com"}'

# Store a memory
curl -X POST localhost:8000/memories \
  -H "Content-Type: application/json" \
  -d '{"content": "Alice prefers Python for backend work",
       "memory_type": "preference", "importance": 0.8,
       "user_id": "<user id>"}'

# Search by meaning
curl -X POST localhost:8000/memories/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Which language does the user like?",
       "user_id": "<user id>", "limit": 5, "min_similarity": 0.3}'
```

Search returns a list of `{"memory": {...}, "similarity": 0.xx}` objects, highest similarity first. `min_similarity` defaults to 0.5.

## API

Users

| Method | Path | Notes |
|---|---|---|
| POST | `/users` | Returns the user and a generated API key |
| GET | `/users` | List users |
| GET | `/users/{id}` | |
| PUT | `/users/{id}` | |
| DELETE | `/users/{id}` | |
| POST | `/users/{id}/regenerate-api-key` | |

Memories

| Method | Path | Notes |
|---|---|---|
| POST | `/memories` | Embeds the content and stores it |
| GET | `/memories/{id}` | |
| PUT | `/memories/{id}` | Re-embeds if the content changes |
| DELETE | `/memories/{id}` | |
| POST | `/memories/search` | Semantic search for one user |
| GET | `/memories/user/{user_id}` | Optional `memory_type`, `skip`, `limit` |
| GET | `/memories/user/{user_id}/stats` | Counts by type, average importance |
| POST | `/memories/user/{user_id}/regenerate-embeddings` | Use after changing the embedding model |
| GET | `/memories/conversation/{conversation_id}` | |

`memory_type` is one of `general`, `fact`, `episode`, `preference`, `instruction`, `summary`. `importance` is a float from 0 to 1.

Conversations

| Method | Path | Notes |
|---|---|---|
| POST | `/conversations` | Optional `initial_message` |
| GET | `/conversations/{id}` | |
| GET | `/conversations/user/{user_id}` | |
| PUT | `/conversations/{id}` | |
| DELETE | `/conversations/{id}` | |
| POST | `/conversations/{id}/messages` | Append a message |
| GET | `/conversations/{id}/messages` | Optional `limit` (most recent N) |
| POST | `/conversations/{id}/chat` | Needs `ANTHROPIC_API_KEY`, otherwise 503 |
| POST | `/conversations/{id}/close` | Marks it inactive |

The chat endpoint searches the user's memories for the message, adds the matches to the prompt, calls Claude, and appends both turns to the conversation. It does not create new memories.

Health: `/health`, `/health/db`, `/health/embeddings`, `/health/ready`, `/health/live`.

## Configuration

Settings come from environment variables or `.env` (see `.env.example`). The ones that matter:

| Variable | Default |
|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://memorycore:memorycore@localhost:5432/memorycore` |
| `ANTHROPIC_API_KEY` | unset (chat disabled) |
| `CLAUDE_MODEL` | `claude-3-sonnet-20240229` |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` |
| `EMBEDDING_DIMENSION` | `384` (must match the model) |
| `MAX_MEMORIES_PER_USER` | `10000` |
| `LOG_LEVEL` | `INFO` |

## Tests

The tests use FastAPI's test client against a real PostgreSQL database with pgvector, because the models use pgvector and PostgreSQL column types. Point `TEST_DATABASE_URL` at an empty database (tables are created and dropped per test):

```bash
docker run -d --name memorycore-test-db -p 55432:5432 \
  -e POSTGRES_USER=memorycore -e POSTGRES_PASSWORD=memorycore \
  -e POSTGRES_DB=memorycore_test pgvector/pgvector:pg16

export TEST_DATABASE_URL=postgresql+asyncpg://memorycore:memorycore@localhost:55432/memorycore_test
pytest -q
ruff check .
```

The search test loads the real embedding model. CI runs ruff and pytest against a pgvector service container on every pull request.

## Limits

- There is no authentication. `POST /users` issues an API key, but no endpoint checks it, so any client can read or change any user's data. Don't expose this to the internet as is.
- CORS allows every origin.
- The default `CLAUDE_MODEL` is a retired model, and the `anthropic` SDK pin is old. Set `CLAUDE_MODEL` to a current model if you use chat. The chat endpoint has no tests.
- The schema is created on startup with no migrations, so model changes need a manual migration or a fresh database.
- `SECRET_KEY`, `SIMILARITY_THRESHOLD` and `DEFAULT_SEARCH_LIMIT` are read into settings but nothing uses them yet. The same goes for the `contexts` table and `ContextService`, which no endpoint exposes.
- Embeddings run on the CPU inside the API process, which is fine for small volumes but will limit throughput.
