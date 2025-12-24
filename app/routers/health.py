"""
Health check router for MemoryCore API.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session, check_database_connection
from app.services.embedding_service import get_embedding_service

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
@router.get("/")
async def health_check():
    """
    Basic health check endpoint.
    
    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "memorycore",
        "version": "1.0.0",
    }


@router.get("/db")
async def database_health():
    """
    Check database connectivity.
    
    Returns:
        Database health status
    """
    is_connected = await check_database_connection()
    
    return {
        "status": "healthy" if is_connected else "unhealthy",
        "database": "connected" if is_connected else "disconnected",
    }


@router.get("/embeddings")
async def embeddings_health():
    """
    Check embedding service status.
    
    Returns:
        Embedding service health status
    """
    embedding_service = get_embedding_service()
    
    try:
        is_available = embedding_service.is_available()
        model_info = embedding_service.get_model_info()
        
        return {
            "status": "healthy" if is_available else "unhealthy",
            "embedding_service": model_info,
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
        }


@router.get("/ready")
async def readiness_check():
    """
    Readiness probe for Kubernetes.
    
    Checks all dependencies and returns ready status.
    """
    checks = {
        "database": await check_database_connection(),
        "embeddings": get_embedding_service().is_available(),
    }
    
    all_ready = all(checks.values())
    
    return {
        "status": "ready" if all_ready else "not_ready",
        "checks": checks,
    }


@router.get("/live")
async def liveness_check():
    """
    Liveness probe for Kubernetes.
    
    Simple check that the service is responding.
    """
    return {"status": "alive"}
