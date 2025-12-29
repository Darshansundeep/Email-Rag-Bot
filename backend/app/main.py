"""Email RAG Bot - Main FastAPI Application"""
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager
import logging
import time
from typing import Callable

from app.core.config import settings
from app.core.database import init_db, close_db
from app.core.redis_client import init_redis, close_redis
from app.core.vector_db import init_chromadb, close_chromadb

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup
    logger.info("Starting Email RAG Bot API...")
    await init_db()
    await init_redis()
    await init_chromadb()
    logger.info("Email RAG Bot API started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Email RAG Bot API...")
    await close_db()
    await close_redis()
    await close_chromadb()
    logger.info("Email RAG Bot API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Email RAG Bot API",
    description="API for Email RAG Bot - Intelligent email querying and report generation",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add GZip compression middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Add rate limit exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def add_security_headers(request: Request, call_next: Callable) -> Response:
    """Add security headers to all responses"""
    response = await call_next(request)
    
    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "no-referrer-when-downgrade"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # Cache control for static responses
    if request.url.path in ["/health", "/"]:
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    
    return response


@app.middleware("http")
async def add_process_time_header(request: Request, call_next: Callable) -> Response:
    """Add response time header for monitoring"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.get("/")
@limiter.limit("100/minute")
async def root(request: Request):
    """Root endpoint"""
    return {
        "message": "Email RAG Bot API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs" if settings.DEBUG else "disabled in production"
    }


@app.get("/health")
@limiter.limit("200/minute")
async def health_check(request: Request):
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "email-rag-bot",
        "timestamp": time.time()
    }


@app.get("/metrics")
@limiter.limit("50/minute")
async def metrics(request: Request):
    """Metrics endpoint for monitoring"""
    return {
        "service": "email-rag-bot",
        "version": "1.0.0",
        "status": "running"
    }


# Import routers
from app.api import email
from app.api import query
from app.api import reports
from app import health
app.include_router(email.router, tags=["email"])
app.include_router(query.router, prefix="/api/v1/query", tags=["query"])
app.include_router(reports.router, tags=["reports"])
app.include_router(health.router, tags=["health"])
# Additional routers will be added in later phases
# from app.api import auth, admin, llm
# app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
# app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])
# app.include_router(llm.router, prefix="/api/v1/llm", tags=["llm"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )
