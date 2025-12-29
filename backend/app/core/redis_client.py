"""Redis client wrapper"""
from redis import asyncio as aioredis
from redis.asyncio import Redis, ConnectionPool
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global Redis client
redis_client: Redis = None
pool: ConnectionPool = None


async def init_redis():
    """Initialize Redis connection"""
    global redis_client, pool
    try:
        pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True
        )
        redis_client = Redis(connection_pool=pool)
        # Test connection
        await redis_client.ping()
        logger.info("Redis connection established successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Redis: {e}")
        raise


async def close_redis():
    """Close Redis connection"""
    global redis_client, pool
    try:
        if redis_client:
            await redis_client.close()
        if pool:
            await pool.disconnect()
        logger.info("Redis connection closed")
    except Exception as e:
        logger.error(f"Error closing Redis: {e}")


async def get_redis() -> Redis:
    """Dependency for getting Redis client"""
    if not redis_client:
        await init_redis()
    return redis_client


class RedisCache:
    """Redis cache wrapper"""
    
    @staticmethod
    async def get(key: str) -> str | None:
        """Get value from cache"""
        try:
            return await redis_client.get(key)
        except Exception as e:
            logger.error(f"Error getting from Redis: {e}")
            return None
    
    @staticmethod
    async def set(key: str, value: str, ttl: int = 3600):
        """Set value in cache with TTL (default 1 hour)"""
        try:
            await redis_client.setex(key, ttl, value)
        except Exception as e:
            logger.error(f"Error setting in Redis: {e}")
    
    @staticmethod
    async def delete(key: str):
        """Delete value from cache"""
        try:
            await redis_client.delete(key)
        except Exception as e:
            logger.error(f"Error deleting from Redis: {e}")
    
    @staticmethod
    async def exists(key: str) -> bool:
        """Check if key exists"""
        try:
            return await redis_client.exists(key) > 0
        except Exception as e:
            logger.error(f"Error checking existence in Redis: {e}")
            return False
    
    @staticmethod
    async def increment(key: str, amount: int = 1) -> int:
        """Increment counter"""
        try:
            return await redis_client.incrby(key, amount)
        except Exception as e:
            logger.error(f"Error incrementing in Redis: {e}")
            return 0
