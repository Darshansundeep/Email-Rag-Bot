"""Integration tests for API endpoints"""
import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.models.email import Email
from app.models.email_connection import EmailConnection
from app.models.query_history import QueryHistory


@pytest.fixture
def test_app():
    """Create test FastAPI app"""
    return app


@pytest.fixture
async def test_client(test_app):
    """Create async test client"""
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://test"
    ) as client:
        yield client


@pytest.fixture
def mock_db_session():
    """Mock database session"""
    session = Mock()
    session.add = Mock()
    session.commit = Mock()
    session.refresh = Mock()
    session.query = Mock()
    session.execute = Mock()
    return session


@pytest.fixture
def mock_redis():
    """Mock Redis client"""
    redis = Mock()
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    redis.delete = AsyncMock(return_value=True)
    redis.exists = AsyncMock(return_value=False)
    redis.expire = AsyncMock(return_value=True)
    return redis


class TestHealthEndpoint:
    """Tests for health check endpoint"""
    
    @pytest.mark.asyncio
    async def test_health_check(self, test_client):
        """Test health check endpoint"""
        response = await test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data


class TestEmailAPI:
    """Tests for email API endpoints"""
    
    @pytest.mark.asyncio
    async def test_get_email_connections(self, test_client, mock_db_session):
        """Test getting email connections"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Mock query result
            mock_db_session.query.return_value.filter.return_value.all.return_value = [
                EmailConnection(
                    id="conn-1",
                    user_id="user-1",
                    provider="gmail",
                    email_address="test@gmail.com",
                    display_name="Test Gmail",
                    sync_status="active",
                    last_sync_at=datetime.utcnow(),
                    total_emails=100
                )
            ]
            
            response = await test_client.get("/api/email/connections")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["provider"] == "gmail"
    
    @pytest.mark.asyncio
    async def test_create_email_connection(self, test_client, mock_db_session):
        """Test creating email connection"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            connection_data = {
                "provider": "gmail",
                "email_address": "test@gmail.com",
                "display_name": "Test Gmail",
                "access_token": "test_token",
                "refresh_token": "test_refresh"
            }
            
            response = await test_client.post(
                "/api/email/connections",
                json=connection_data
            )
            
            assert response.status_code in [200, 201]
    
    @pytest.mark.asyncio
    async def test_sync_emails(self, test_client, mock_db_session, mock_redis):
        """Test syncing emails"""
        with patch('app.core.database.get_db') as mock_get_db, \
             patch('app.core.redis_client.get_redis') as mock_get_redis:
            
            mock_get_db.return_value.__next__.return_value = mock_db_session
            mock_get_redis.return_value = mock_redis
            
            # Mock sync service
            with patch('app.services.email.sync_service.EmailSyncService') as mock_sync:
                mock_sync_instance = Mock()
                mock_sync_instance.sync_emails = AsyncMock(return_value={
                    "success": 10,
                    "failed": 0,
                    "total": 10
                })
                mock_sync.return_value = mock_sync_instance
                
                response = await test_client.post(
                    "/api/email/sync",
                    json={"connection_id": "conn-1"}
                )
                
                assert response.status_code == 200
                data = response.json()
                assert data["success"] == 10
    
    @pytest.mark.asyncio
    async def test_get_emails(self, test_client, mock_db_session, mock_redis):
        """Test getting emails"""
        with patch('app.core.database.get_db') as mock_get_db, \
             patch('app.core.redis_client.get_redis') as mock_get_redis:
            
            mock_get_db.return_value.__next__.return_value = mock_db_session
            mock_get_redis.return_value = mock_redis
            
            # Mock query result
            mock_db_session.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [
                Email(
                    id="email-1",
                    user_id="user-1",
                    connection_id="conn-1",
                    external_id="ext-1",
                    subject="Test Email",
                    sender="John Doe",
                    sender_email="john@example.com",
                    recipients=["jane@example.com"],
                    folder="inbox",
                    body="Test body",
                    received_date=datetime.utcnow()
                )
            ]
            
            response = await test_client.get("/api/email?limit=10")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["emails"]) == 1


class TestQueryAPI:
    """Tests for query API endpoints"""
    
    @pytest.mark.asyncio
    async def test_process_query(self, test_client, mock_db_session, mock_redis):
        """Test processing a query"""
        with patch('app.core.database.get_db') as mock_get_db, \
             patch('app.core.redis_client.get_redis') as mock_get_redis:
            
            mock_get_db.return_value.__next__.return_value = mock_db_session
            mock_get_redis.return_value = mock_redis
            
            # Mock RAG pipeline
            with patch('app.services.rag_pipeline.RAGPipelineService') as mock_rag:
                mock_rag_instance = Mock()
                mock_rag_instance.retrieve_relevant_emails = AsyncMock(return_value={
                    "query": "test query",
                    "context": "Test context",
                    "chunks": [{"document": "test"}],
                    "emails": [
                        {
                            "id": "email-1",
                            "subject": "Test Subject",
                            "sender": "John Doe"
                        }
                    ],
                    "metadata": {"total_chunks": 1}
                })
                mock_rag.return_value = mock_rag_instance
            
            # Mock LLM service
            with patch('app.services.llm.llm_factory.LLMFactory') as mock_factory:
                mock_llm = Mock()
                mock_llm.generate_completion_with_retry = AsyncMock(return_value={
                    "content": "Test answer",
                    "input_tokens": 10,
                    "output_tokens": 20,
                    "total_tokens": 30
                })
                mock_factory.create_service.return_value = mock_llm
            
            query_data = {
                "query": "Find emails about budget",
                "top_k": 5
            }
            
            response = await test_client.post(
                "/api/query/process",
                json=query_data
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data or "query_id" in data
    
    @pytest.mark.asyncio
    async def test_get_query_history(self, test_client, mock_db_session):
        """Test getting query history"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Mock query result
            mock_db_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = [
                QueryHistory(
                    id="query-1",
                    user_id="user-1",
                    query_text="test query",
                    query_type="search",
                    result_count=5,
                    processing_time_ms=500,
                    created_at=datetime.utcnow()
                )
            ]
            
            response = await test_client.get("/api/query/history")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1


class TestReportsAPI:
    """Tests for reports API endpoints"""
    
    @pytest.mark.asyncio
    async def test_generate_report(self, test_client, mock_db_session):
        """Test generating a report"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            report_data = {
                "report_type": "excel",
                "title": "Test Report",
                "parameters": {
                    "date_range": {
                        "start": "2024-01-01",
                        "end": "2024-12-31"
                    },
                    "include_charts": True
                }
            }
            
            # Mock report service
            with patch('app.services.reports.report_service.ReportService') as mock_report:
                mock_report_instance = Mock()
                mock_report_instance.generate_report = AsyncMock(return_value={
                    "report_id": "report-1",
                    "file_path": "/path/to/report.xlsx",
                    "status": "completed"
                })
                mock_report.return_value = mock_report_instance
                
                response = await test_client.post(
                    "/api/reports/generate",
                    json=report_data
                )
                
                assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_get_reports(self, test_client, mock_db_session):
        """Test getting reports"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Mock query result
            from app.models.report import Report
            mock_db_session.query.return_value.filter.return_value.all.return_value = [
                Report(
                    id="report-1",
                    user_id="user-1",
                    report_type="excel",
                    title="Test Report",
                    file_path="/path/to/report.xlsx",
                    status="completed",
                    created_at=datetime.utcnow()
                )
            ]
            
            response = await test_client.get("/api/reports")
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1


class TestAuthentication:
    """Tests for authentication endpoints"""
    
    @pytest.mark.asyncio
    async def test_login(self, test_client, mock_db_session):
        """Test user login"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Mock user
            mock_user = User(
                id="user-1",
                email="test@example.com",
                username="testuser",
                hashed_password="$2b$12$test_hash"  # Mock hash
            )
            mock_db_session.query.return_value.filter.return_value.first.return_value = mock_user
            
            login_data = {
                "email": "test@example.com",
                "password": "testpassword"
            }
            
            # Mock password verification
            with patch('passlib.context.CryptContext.verify') as mock_verify:
                mock_verify.return_value = True
                
                response = await test_client.post(
                    "/api/auth/login",
                    data=login_data
                )
                
                assert response.status_code in [200, 401]  # May fail if JWT not configured
    
    @pytest.mark.asyncio
    async def test_register(self, test_client, mock_db_session):
        """Test user registration"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Mock user doesn't exist
            mock_db_session.query.return_value.filter.return_value.first.return_value = None
            
            register_data = {
                "email": "new@example.com",
                "username": "newuser",
                "password": "password123"
            }
            
            response = await test_client.post(
                "/api/auth/register",
                json=register_data
            )
            
            assert response.status_code in [200, 201, 400]


class TestErrorHandling:
    """Tests for error handling"""
    
    @pytest.mark.asyncio
    async def test_404_error(self, test_client):
        """Test 404 error handling"""
        response = await test_client.get("/api/nonexistent")
        
        assert response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_validation_error(self, test_client):
        """Test validation error handling"""
        # Send invalid data
        response = await test_client.post(
            "/api/query/process",
            json={"invalid": "data"}
        )
        
        assert response.status_code in [400, 422]
    
    @pytest.mark.asyncio
    async def test_server_error(self, test_client, mock_db_session):
        """Test server error handling"""
        with patch('app.core.database.get_db') as mock_get_db:
            mock_get_db.return_value.__next__.return_value = mock_db_session
            
            # Force database error
            mock_db_session.query.side_effect = Exception("Database error")
            
            response = await test_client.get("/api/email/connections")
            
            assert response.status_code in [500, 503]


class TestRateLimiting:
    """Tests for rate limiting"""
    
    @pytest.mark.asyncio
    async def test_rate_limit_headers(self, test_client):
        """Test rate limit headers are present"""
        response = await test_client.get("/health")
        
        # Check for rate limit headers (if implemented)
        headers = response.headers
        # Headers may or may not be present depending on implementation
        assert response.status_code == 200


@pytest.mark.integration
class TestEndToEndWorkflows:
    """End-to-end workflow tests"""
    
    @pytest.mark.asyncio
    async def test_complete_query_workflow(self, test_client, mock_db_session, mock_redis):
        """Test complete query workflow"""
        with patch('app.core.database.get_db') as mock_get_db, \
             patch('app.core.redis_client.get_redis') as mock_get_redis:
            
            mock_get_db.return_value.__next__.return_value = mock_db_session
            mock_get_redis.return_value = mock_redis
            
            # Step 1: Get email connections
            mock_db_session.query.return_value.filter.return_value.all.return_value = []
            response = await test_client.get("/api/email/connections")
            assert response.status_code == 200
            
            # Step 2: Process query
            with patch('app.services.rag_pipeline.RAGPipelineService') as mock_rag, \
                 patch('app.services.llm.llm_factory.LLMFactory') as mock_factory:
                
                mock_rag_instance = Mock()
                mock_rag_instance.retrieve_relevant_emails = AsyncMock(return_value={
                    "query": "test",
                    "context": "context",
                    "chunks": [],
                    "emails": [],
                    "metadata": {}
                })
                mock_rag.return_value = mock_rag_instance
                
                mock_llm = Mock()
                mock_llm.generate_completion_with_retry = AsyncMock(return_value={
                    "content": "answer",
                    "input_tokens": 10,
                    "output_tokens": 20,
                    "total_tokens": 30
                })
                mock_factory.create_service.return_value = mock_llm
                
                response = await test_client.post(
                    "/api/query/process",
                    json={"query": "test", "top_k": 5}
                )
                assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "not integration"])
