"""Health Check Module for Email RAG Bot"""
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any
import time
import logging

from app.core.database import get_db
from app.core.redis_client import get_redis
from app.core.vector_db import get_chromadb

logger = logging.getLogger(__name__)

router = APIRouter()


async def check_database() -> Dict[str, Any]:
    """Check PostgreSQL database health"""
    try:
        start_time = time.time()
        async for db in get_db():
            # Execute a simple query to check connection
            await db.execute("SELECT 1")
            response_time = (time.time() - start_time) * 1000
            return {
                "status": "healthy",
                "response_time_ms": round(response_time, 2),
                "message": "Database connection successful"
            }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "message": "Database connection failed"
        }


async def check_redis() -> Dict[str, Any]:
    """Check Redis health"""
    try:
        start_time = time.time()
        redis = await get_redis()
        await redis.ping()
        response_time = (time.time() - start_time) * 1000
        
        # Get Redis info
        info = await redis.info()
        connected_clients = info.get('connected_clients', 0)
        used_memory = info.get('used_memory_human', '0B')
        
        return {
            "status": "healthy",
            "response_time_ms": round(response_time, 2),
            "connected_clients": connected_clients,
            "used_memory": used_memory,
            "message": "Redis connection successful"
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "message": "Redis connection failed"
        }


async def check_chromadb() -> Dict[str, Any]:
    """Check ChromaDB health"""
    try:
        start_time = time.time()
        client = await get_chromadb()
        # Get heartbeat to check connection
        heartbeat = client.heartbeat()
        response_time = (time.time() - start_time) * 1000
        
        # Get collection count
        collection = client.get_collection("email_embeddings")
        count = collection.count()
        
        return {
            "status": "healthy",
            "response_time_ms": round(response_time, 2),
            "collection_count": count,
            "message": "ChromaDB connection successful"
        }
    except Exception as e:
        logger.error(f"ChromaDB health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "message": "ChromaDB connection failed"
        }


async def check_llm_providers() -> Dict[str, Any]:
    """Check LLM providers availability"""
    from app.core.config import settings
    
    providers = {
        "openai": {
            "available": bool(settings.OPENAI_API_KEY),
            "status": "not_configured" if not settings.OPENAI_API_KEY else "configured"
        },
        "anthropic": {
            "available": bool(settings.ANTHROPIC_API_KEY),
            "status": "not_configured" if not settings.ANTHROPIC_API_KEY else "configured"
        },
        "ollama": {
            "available": bool(settings.OLLAMA_BASE_URL),
            "status": "not_configured" if not settings.OLLAMA_BASE_URL else "configured"
        }
    }
    
    available_count = sum(1 for p in providers.values() if p["available"])
    
    return {
        "status": "healthy" if available_count > 0 else "degraded",
        "available_providers": available_count,
        "providers": providers,
        "message": f"{available_count} LLM provider(s) configured"
    }


@router.get("/health")
async def health_check():
    """
    Basic health check endpoint
    Returns simple status without checking dependencies
    """
    return {
        "status": "healthy",
        "service": "email-rag-bot",
        "version": "1.0.0",
        "timestamp": time.time()
    }


@router.get("/health/ready")
async def readiness_check():
    """
    Readiness check endpoint
    Checks if the application is ready to receive traffic
    """
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "chromadb": await check_chromadb()
    }
    
    # Determine overall readiness
    all_healthy = all(check["status"] == "healthy" for check in checks.values())
    
    status_code = status.HTTP_200_OK if all_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    
    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
        "timestamp": time.time()
    }, status_code


@router.get("/health/live")
async def liveness_check():
    """
    Liveness check endpoint
    Checks if the application is running
    """
    return {
        "status": "alive",
        "service": "email-rag-bot",
        "version": "1.0.0",
        "timestamp": time.time()
    }


@router.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check endpoint
    Checks all dependencies and returns detailed status
    """
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "chromadb": await check_chromadb(),
        "llm_providers": await check_llm_providers()
    }
    
    # Determine overall health
    critical_checks = ["database", "redis", "chromadb"]
    all_critical_healthy = all(
        checks[check]["status"] == "healthy" 
        for check in critical_checks
    )
    
    overall_status = "healthy" if all_critical_healthy else "unhealthy"
    status_code = status.HTTP_200_OK if all_critical_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    
    return {
        "status": overall_status,
        "service": "email-rag-bot",
        "version": "1.0.0",
        "checks": checks,
        "summary": {
            "total_checks": len(checks),
            "healthy_checks": sum(1 for c in checks.values() if c["status"] == "healthy"),
            "unhealthy_checks": sum(1 for c in checks.values() if c["status"] == "unhealthy"),
            "degraded_checks": sum(1 for c in checks.values() if c["status"] == "degraded")
        },
        "timestamp": time.time()
    }, status_code
