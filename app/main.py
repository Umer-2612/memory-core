"""
MemoryCore - FastAPI AI Memory System

A production-ready API for persistent AI memory with semantic search.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_database, close_database
from app.routers import (
    conversation_router,
    health_router,
    memory_router,
    user_router,
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format=settings.log_format,
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.
    
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting MemoryCore API...")
    
    try:
        await init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

    try:
        # Pre-load embedding model
        from app.services.embedding_service import get_embedding_service
        embedding_service = get_embedding_service()
        if embedding_service.is_available():
            logger.info(f"Embedding service ready: {embedding_service.model_name}")
        else:
            logger.warning("Embedding service not available")
    except Exception as e:
        logger.warning(f"Failed to initialize embedding service: {e}")

    logger.info("MemoryCore API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down MemoryCore API...")
    await close_database()
    logger.info("MemoryCore API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="""
# MemoryCore API

A production-ready AI memory system with semantic search capabilities.

## Features

- **Persistent Memory Storage**: Store and retrieve AI memories with automatic embedding generation
- **Semantic Search**: Find relevant memories using vector similarity search
- **Conversation Management**: Manage multi-turn conversations with history
- **Claude Integration**: Chat with Claude using memory-aware context
- **User Management**: Multi-user support with API key authentication

## Quick Start

1. Create a user to get an API key
2. Store some memories
3. Search for relevant memories
4. Start a conversation with Claude

## Authentication

Some endpoints require an API key. Include it in the `X-API-Key` header.
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle ValueError exceptions."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal error occurred"},
    )


# Include routers
app.include_router(health_router)
app.include_router(user_router)
app.include_router(memory_router)
app.include_router(conversation_router)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint.
    
    Returns API information and links to documentation.
    """
    return {
        "name": "MemoryCore API",
        "version": settings.api_version,
        "description": "AI Memory System with Semantic Search",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_debug,
    )
