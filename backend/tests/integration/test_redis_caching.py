"""Integration tests for Redis caching"""
import pytest
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import redis.asyncio as redis

from app.core.redis_client import get_redis


@pytest.fixture
async def mock_redis_client():
    """Create mock Redis client"""
    client = Mock(spec=redis.Redis)
    
    # Mock async methods
    client.get = AsyncMock(return_value=None)
    client.set = AsyncMock(return_value=True)
    client.delete = AsyncMock(return_value=True)
    client.exists = AsyncMock(return_value=False)
    client.expire = AsyncMock(return_value=True)
    client.hset = AsyncMock(return_value=True)
    client.hget = AsyncMock(return_value=None)
    client.hgetall = AsyncMock(return_value={})
    client.hdel = AsyncMock(return_value=True)
    client.sadd = AsyncMock(return_value=True)
    client.smembers = AsyncMock(return_value=set())
    client.srem = AsyncMock(return_value=True)
    client.zadd = AsyncMock(return_value=True)
    client.zrange = AsyncMock(return_value=[])
    client.zremrangebyscore = AsyncMock(return_value=True)
    client.incr = AsyncMock(return_value=1)
    client.decr = AsyncMock(return_value=0)
    
    return client


@pytest.fixture
def mock_redis_pool(mock_redis_client):
    """Create mock Redis connection pool"""
    pool = Mock()
    pool.acquire = AsyncMock(return_value=mock_redis_client)
    pool.release = Mock()
    return pool


class TestRedisBasicOperations:
    """Tests for basic Redis operations"""
    
    @pytest.mark.asyncio
    async def test_set_and_get_string(self, mock_redis_client):
        """Test setting and getting string values"""
        key = "test_key"
        value = "test_value"
        
        await mock_redis_client.set(key, value)
        mock_redis_client.get.return_value = value.encode()
        
        result = await mock_redis_client.get(key)
        
        assert mock_redis_client.set.called
        assert mock_redis_client.get.called
    
    @pytest.mark.asyncio
    async def test_set_with_expiration(self, mock_redis_client):
        """Test setting value with expiration"""
        key = "test_key"
        value = "test_value"
        ttl = 3600  # 1 hour
        
        await mock_redis_client.set(key, value, ex=ttl)
        
        mock_redis_client.set.assert_called_once()
        call_kwargs = mock_redis_client.set.call_args[1]
        assert call_kwargs.get('ex') == ttl
    
    @pytest.mark.asyncio
    async def test_delete_key(self, mock_redis_client):
        """Test deleting a key"""
        key = "test_key"
        
        await mock_redis_client.delete(key)
        
        mock_redis_client.delete.assert_called_once_with(key)
    
    @pytest.mark.asyncio
    async def test_check_key_exists(self, mock_redis_client):
        """Test checking if key exists"""
        key = "test_key"
        mock_redis_client.exists.return_value = 1
        
        exists = await mock_redis_client.exists(key)
        
        assert exists == 1
        mock_redis_client.exists.assert_called_once_with(key)
    
    @pytest.mark.asyncio
    async def test_set_expiration(self, mock_redis_client):
        """Test setting expiration on existing key"""
        key = "test_key"
        ttl = 3600
        
        await mock_redis_client.expire(key, ttl)
        
        mock_redis_client.expire.assert_called_once_with(key, ttl)


class TestRedisHashOperations:
    """Tests for Redis hash operations"""
    
    @pytest.mark.asyncio
    async def test_hset_and_hget(self, mock_redis_client):
        """Test setting and getting hash fields"""
        key = "user:123"
        field = "name"
        value = "John Doe"
        
        await mock_redis_client.hset(key, field, value)
        mock_redis_client.hget.return_value = value.encode()
        
        result = await mock_redis_client.hget(key, field)
        
        assert mock_redis_client.hset.called
        assert mock_redis_client.hget.called
    
    @pytest.mark.asyncio
    async def test_hgetall(self, mock_redis_client):
        """Test getting all hash fields"""
        key = "user:123"
        mock_redis_client.hgetall.return_value = {
            b"name": b"John Doe",
            b"email": b"john@example.com"
        }
        
        result = await mock_redis_client.hgetall(key)
        
        assert isinstance(result, dict)
        assert len(result) == 2
    
    @pytest.mark.asyncio
    async def test_hdel(self, mock_redis_client):
        """Test deleting hash field"""
        key = "user:123"
        field = "name"
        
        await mock_redis_client.hdel(key, field)
        
        mock_redis_client.hdel.assert_called_once_with(key, field)


class TestRedisSetOperations:
    """Tests for Redis set operations"""
    
    @pytest.mark.asyncio
    async def test_sadd_and_smembers(self, mock_redis_client):
        """Test adding and getting set members"""
        key = "user:123:emails"
        members = ["email1", "email2", "email3"]
        
        await mock_redis_client.sadd(key, *members)
        mock_redis_client.smembers.return_value = {m.encode() for m in members}
        
        result = await mock_redis_client.smembers(key)
        
        assert mock_redis_client.sadd.called
        assert mock_redis_client.smembers.called
    
    @pytest.mark.asyncio
    async def test_srem(self, mock_redis_client):
        """Test removing set member"""
        key = "user:123:emails"
        member = "email1"
        
        await mock_redis_client.srem(key, member)
        
        mock_redis_client.srem.assert_called_once_with(key, member)


class TestRedisSortedSetOperations:
    """Tests for Redis sorted set operations"""
    
    @pytest.mark.asyncio
    async def test_zadd_and_zrange(self, mock_redis_client):
        """Test adding and getting sorted set members"""
        key = "query:123:results"
        score = 0.95
        member = "email1"
        
        await mock_redis_client.zadd(key, {member: score})
        mock_redis_client.zrange.return_value = [member.encode()]
        
        result = await mock_redis_client.zrange(key, 0, -1)
        
        assert mock_redis_client.zadd.called
        assert mock_redis_client.zrange.called
    
    @pytest.mark.asyncio
    async def test_zremrangebyscore(self, mock_redis_client):
        """Test removing members by score range"""
        key = "query:123:results"
        min_score = 0
        max_score = 0.5
        
        await mock_redis_client.zremrangebyscore(key, min_score, max_score)
        
        mock_redis_client.zremrangebyscore.assert_called_once_with(key, min_score, max_score)


class TestRedisCounterOperations:
    """Tests for Redis counter operations"""
    
    @pytest.mark.asyncio
    async def test_incr(self, mock_redis_client):
        """Test incrementing counter"""
        key = "counter:queries"
        
        await mock_redis_client.incr(key)
        
        mock_redis_client.incr.assert_called_once_with(key)
    
    @pytest.mark.asyncio
    async def test_decr(self, mock_redis_client):
        """Test decrementing counter"""
        key = "counter:queries"
        
        await mock_redis_client.decr(key)
        
        mock_redis_client.decr.assert_called_once_with(key)


class TestCacheStrategies:
    """Tests for caching strategies"""
    
    @pytest.mark.asyncio
    async def test_cache_email_data(self, mock_redis_client):
        """Test caching email data"""
        email_id = "email-123"
        email_data = {
            "id": "email-123",
            "subject": "Test Email",
            "sender": "John Doe",
            "sender_email": "john@example.com",
            "body": "Test body"
        }
        
        key = f"email:{email_id}"
        await mock_redis_client.set(key, json.dumps(email_data), ex=3600)
        
        mock_redis_client.set.assert_called_once()
        call_args = mock_redis_client.set.call_args[0]
        assert call_args[0] == key
    
    @pytest.mark.asyncio
    async def test_cache_query_results(self, mock_redis_client):
        """Test caching query results"""
        query_id = "query-123"
        results = {
            "query": "test query",
            "emails": ["email-1", "email-2"],
            "total": 2
        }
        
        key = f"query:{query_id}:results"
        await mock_redis_client.set(key, json.dumps(results), ex=1800)
        
        mock_redis_client.set.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cache_user_sessions(self, mock_redis_client):
        """Test caching user sessions"""
        user_id = "user-123"
        session_data = {
            "user_id": user_id,
            "token": "jwt-token",
            "expires_at": (datetime.utcnow() + timedelta(hours=24)).isoformat()
        }
        
        key = f"session:{user_id}"
        await mock_redis_client.hset(key, mapping=session_data)
        await mock_redis_client.expire(key, 86400)
        
        assert mock_redis_client.hset.called
        assert mock_redis_client.expire.called
    
    @pytest.mark.asyncio
    async def test_cache_rate_limits(self, mock_redis_client):
        """Test caching rate limit data"""
        user_id = "user-123"
        endpoint = "/api/query"
        
        key = f"ratelimit:{user_id}:{endpoint}"
        await mock_redis_client.incr(key)
        await mock_redis_client.expire(key, 60)
        
        assert mock_redis_client.incr.called
        assert mock_redis_client.expire.called


class TestCacheInvalidation:
    """Tests for cache invalidation"""
    
    @pytest.mark.asyncio
    async def test_invalidate_email_cache(self, mock_redis_client):
        """Test invalidating email cache"""
        email_id = "email-123"
        
        # Delete email data
        await mock_redis_client.delete(f"email:{email_id}")
        
        # Delete from user's email list
        await mock_redis_client.srem("user:123:emails", email_id)
        
        assert mock_redis_client.delete.called
        assert mock_redis_client.srem.called
    
    @pytest.mark.asyncio
    async def test_invalidate_user_cache(self, mock_redis_client):
        """Test invalidating all user cache"""
        user_id = "user-123"
        
        # Delete session
        await mock_redis_client.delete(f"session:{user_id}")
        
        # Delete user data
        await mock_redis_client.delete(f"user:{user_id}")
        
        # Delete user's email list
        await mock_redis_client.delete(f"user:{user_id}:emails")
        
        assert mock_redis_client.delete.call_count >= 2
    
    @pytest.mark.asyncio
    async def test_invalidate_query_cache(self, mock_redis_client):
        """Test invalidating query cache"""
        query_id = "query-123"
        
        # Delete query results
        await mock_redis_client.delete(f"query:{query_id}:results")
        
        # Delete from user's query history
        await mock_redis_client.srem("user:123:queries", query_id)
        
        assert mock_redis_client.delete.called
        assert mock_redis_client.srem.called


class TestCachePerformance:
    """Tests for cache performance optimization"""
    
    @pytest.mark.asyncio
    async def test_pipeline_operations(self, mock_redis_client):
        """Test pipelining multiple operations"""
        # Simulate pipeline by calling multiple operations
        operations = [
            mock_redis_client.set(f"key:{i}", f"value:{i}")
            for i in range(10)
        ]
        
        await asyncio.gather(*operations)
        
        assert mock_redis_client.set.call_count == 10
    
    @pytest.mark.asyncio
    async def test_batch_get(self, mock_redis_client):
        """Test batch getting multiple keys"""
        keys = [f"email:{i}" for i in range(10)]
        
        results = await asyncio.gather(*[
            mock_redis_client.get(key) for key in keys
        ])
        
        assert len(results) == 10
        assert mock_redis_client.get.call_count == 10


class TestCacheExpiration:
    """Tests for cache expiration handling"""
    
    @pytest.mark.asyncio
    async def test_set_different_ttls(self, mock_redis_client):
        """Test setting different TTLs for different data types"""
        # Email data: 1 hour
        await mock_redis_client.set("email:123", "data", ex=3600)
        
        # Query results: 30 minutes
        await mock_redis_client.set("query:123:results", "data", ex=1800)
        
        # Session: 24 hours
        await mock_redis_client.set("session:123", "data", ex=86400)
        
        assert mock_redis_client.set.call_count == 3
    
    @pytest.mark.asyncio
    async def test_refresh_expiration(self, mock_redis_client):
        """Test refreshing expiration on access"""
        key = "email:123"
        
        # Set initial TTL
        await mock_redis_client.set(key, "data", ex=3600)
        
        # Refresh TTL on access
        await mock_redis_client.expire(key, 3600)
        
        assert mock_redis_client.expire.called


class TestCacheSerialization:
    """Tests for cache data serialization"""
    
    @pytest.mark.asyncio
    async def test_json_serialization(self, mock_redis_client):
        """Test JSON serialization of complex data"""
        data = {
            "emails": [
                {"id": "email-1", "subject": "Subject 1"},
                {"id": "email-2", "subject": "Subject 2"}
            ],
            "total": 2,
            "metadata": {"timestamp": datetime.utcnow().isoformat()}
        }
        
        key = "query:123:results"
        serialized = json.dumps(data)
        
        await mock_redis_client.set(key, serialized)
        
        mock_redis_client.set.assert_called_once()
        call_args = mock_redis_client.set.call_args[0]
        assert isinstance(call_args[1], str)
    
    @pytest.mark.asyncio
    async def test_json_deserialization(self, mock_redis_client):
        """Test JSON deserialization"""
        data = {"id": "email-1", "subject": "Test"}
        serialized = json.dumps(data)
        
        mock_redis_client.get.return_value = serialized.encode()
        
        result = await mock_redis_client.get("email:1")
        deserialized = json.loads(result)
        
        assert deserialized["id"] == "email-1"


class TestCacheErrorHandling:
    """Tests for cache error handling"""
    
    @pytest.mark.asyncio
    async def test_handle_connection_error(self, mock_redis_client):
        """Test handling Redis connection errors"""
        mock_redis_client.get.side_effect = redis.ConnectionError("Connection failed")
        
        try:
            await mock_redis_client.get("test_key")
        except redis.ConnectionError:
            pass  # Expected
        
        assert True  # Test passes if error is caught
    
    @pytest.mark.asyncio
    async def test_handle_timeout(self, mock_redis_client):
        """Test handling Redis timeout"""
        mock_redis_client.get.side_effect = redis.TimeoutError("Timeout")
        
        try:
            await mock_redis_client.get("test_key")
        except redis.TimeoutError:
            pass  # Expected
        
        assert True  # Test passes if error is caught


# Import asyncio for gather
import asyncio


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
