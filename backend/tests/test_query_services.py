"""Unit tests for query processing services"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
import json

# Import services
from app.services.llm.openai_service import OpenAILLMService
from app.services.llm.anthropic_service import AnthropicLLMService
from app.services.llm.ollama_service import OllamaLLMService
from app.services.llm.llm_factory import LLMFactory
from app.services.query.query_understanding import QueryUnderstandingService
from app.services.query.response_generation import ResponseGenerationService
from app.services.query.conversation_manager import ConversationManager
from app.services.query.query_analytics import QueryAnalytics
from app.services.query.query_service import QueryService


@pytest.fixture
def mock_llm_service():
    """Create a mock LLM service"""
    llm = Mock()
    llm.generate_completion_with_retry = AsyncMock(return_value={
        'content': 'Test response',
        'input_tokens': 10,
        'output_tokens': 20,
        'total_tokens': 30,
        'cost': 0.001,
        'model': 'gpt-4o-mini'
    })
    return llm


@pytest.fixture
def mock_rag_pipeline():
    """Create a mock RAG pipeline"""
    rag = Mock()
    rag.retrieve_relevant_emails = AsyncMock(return_value={
        'query': 'test query',
        'context': 'Test context',
        'chunks': [{'document': 'test chunk'}],
        'emails': [
            {
                'id': 'email-1',
                'subject': 'Test Subject',
                'sender': 'John Doe',
                'sender_email': 'john@example.com',
                'received_date': '2024-01-15T10:00:00Z',
                'folder': 'inbox',
                'has_attachments': False,
                'attachment_count': 0
            }
        ],
        'metadata': {
            'email_ids': ['email-1'],
            'total_chunks': 1
        }
    })
    return rag


class TestOpenAILLMService:
    """Tests for OpenAI LLM service"""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test service initialization"""
        service = OpenAILLMService(
            api_key="test-key",
            model="gpt-4o-mini"
        )
        
        assert service.model == "gpt-4o-mini"
        assert service.api_key == "test-key"
        assert service.get_model_name() == "gpt-4o-mini"
    
    @pytest.mark.asyncio
    async def test_unsupported_model(self):
        """Test unsupported model raises error"""
        with pytest.raises(ValueError):
            OpenAILLMService(
                api_key="test-key",
                model="unsupported-model"
            )
    
    @pytest.mark.asyncio
    async def test_get_model_info(self):
        """Test getting model information"""
        service = OpenAILLMService(
            api_key="test-key",
            model="gpt-4o-mini"
        )
        
        info = service.get_model_info()
        
        assert 'model' in info
        assert 'max_tokens' in info
        assert 'input_cost_per_1k' in info
        assert 'output_cost_per_1k' in info


class TestAnthropicLLMService:
    """Tests for Anthropic LLM service"""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test service initialization"""
        service = AnthropicLLMService(
            api_key="test-key",
            model="claude-3-5-sonnet-20241022"
        )
        
        assert service.model == "claude-3-5-sonnet-20241022"
        assert service.api_key == "test-key"
    
    @pytest.mark.asyncio
    async def test_unsupported_model(self):
        """Test unsupported model raises error"""
        with pytest.raises(ValueError):
            AnthropicLLMService(
                api_key="test-key",
                model="unsupported-model"
            )


class TestOllamaLLMService:
    """Tests for Ollama LLM service"""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test service initialization"""
        service = OllamaLLMService(
            base_url="http://localhost:11434",
            model="mistral"
        )
        
        assert service.model == "mistral"
        assert service.base_url == "http://localhost:11434"
    
    @pytest.mark.asyncio
    async def test_get_model_info(self):
        """Test getting model information"""
        service = OllamaLLMService(model="mistral")
        
        info = service.get_model_info()
        
        assert 'model' in info
        assert 'max_tokens' in info
        assert info['local'] is True
        assert info['cost'] == 0.0


class TestLLMFactory:
    """Tests for LLM factory"""
    
    @pytest.mark.asyncio
    async def test_create_openai_service(self):
        """Test creating OpenAI service"""
        config = {
            'api_key': 'test-key',
            'model': 'gpt-4o-mini'
        }
        
        service = LLMFactory.create_service('openai', config)
        
        assert isinstance(service, OpenAILLMService)
        assert service.model == 'gpt-4o-mini'
    
    @pytest.mark.asyncio
    async def test_create_anthropic_service(self):
        """Test creating Anthropic service"""
        config = {
            'api_key': 'test-key',
            'model': 'claude-3-5-sonnet-20241022'
        }
        
        service = LLMFactory.create_service('anthropic', config)
        
        assert isinstance(service, AnthropicLLMService)
        assert service.model == 'claude-3-5-sonnet-20241022'
    
    @pytest.mark.asyncio
    async def test_create_ollama_service(self):
        """Test creating Ollama service"""
        config = {
            'base_url': 'http://localhost:11434',
            'model': 'mistral'
        }
        
        service = LLMFactory.create_service('ollama', config)
        
        assert isinstance(service, OllamaLLMService)
        assert service.model == 'mistral'
    
    @pytest.mark.asyncio
    async def test_unsupported_provider(self):
        """Test unsupported provider raises error"""
        with pytest.raises(ValueError):
            LLMFactory.create_service('unsupported', {})
    
    @pytest.mark.asyncio
    async def test_get_supported_providers(self):
        """Test getting supported providers"""
        providers = LLMFactory.get_supported_providers()
        
        assert 'openai' in providers
        assert 'anthropic' in providers
        assert 'ollama' in providers


class TestQueryUnderstandingService:
    """Tests for query understanding service"""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test service initialization"""
        service = QueryUnderstandingService()
        
        assert service is not None
        assert service.date_regex is not None
    
    @pytest.mark.asyncio
    async def test_analyze_search_query(self):
        """Test analyzing a search query"""
        service = QueryUnderstandingService()
        
        result = await service.analyze_query("Find emails about budget")
        
        assert 'query_type' in result
        assert 'entities' in result
        assert 'intent' in result
        assert 'confidence' in result
    
    @pytest.mark.asyncio
    async def test_analyze_summary_query(self):
        """Test analyzing a summary query"""
        service = QueryUnderstandingService()
        
        result = await service.analyze_query("Summarize emails from last week")
        
        assert result['query_type'] == 'summary'
        assert 'entities' in result
        assert 'dates' in result['entities']
    
    @pytest.mark.asyncio
    async def test_analyze_query_with_dates(self):
        """Test analyzing query with dates"""
        service = QueryUnderstandingService()
        
        result = await service.analyze_query("Find emails from January 2024")
        
        assert 'dates' in result['entities']
        assert len(result['entities']['dates']) > 0
    
    @pytest.mark.asyncio
    async def test_analyze_query_with_email(self):
        """Test analyzing query with email address"""
        service = QueryUnderstandingService()
        
        result = await service.analyze_query("Find emails from john@example.com")
        
        assert 'emails' in result['entities']
        assert 'john@example.com' in result['entities']['emails']
    
    @pytest.mark.asyncio
    async def test_rewritten_query(self):
        """Test query rewriting"""
        service = QueryUnderstandingService()
        
        result = await service.analyze_query("Find emails from john@example.com")
        
        assert 'rewritten_query' in result
        assert 'john@example.com' in result['rewritten_query']


class TestResponseGenerationService:
    """Tests for response generation service"""
    
    @pytest.mark.asyncio
    async def test_generate_response(self, mock_llm_service, mock_rag_pipeline):
        """Test generating a response"""
        service = ResponseGenerationService(mock_llm_service)
        
        result = await service.generate_response(
            query="test query",
            context=mock_rag_pipeline.retrieve_relevant_emails.return_value,
            response_type='answer'
        )
        
        assert 'content' in result
        assert 'response_type' in result
        assert 'citations' in result
        assert 'confidence' in result
        assert 'metadata' in result
    
    @pytest.mark.asyncio
    async def test_generate_summary(self, mock_llm_service):
        """Test generating a summary"""
        service = ResponseGenerationService(mock_llm_service)
        
        emails = [
            {
                'id': 'email-1',
                'subject': 'Test Subject',
                'sender': 'John Doe'
            }
        ]
        
        result = await service.generate_summary(emails, 'brief')
        
        assert 'summary' in result
        assert 'summary_type' in result
        assert 'email_count' in result
    
    @pytest.mark.asyncio
    async def test_generate_report(self, mock_llm_service):
        """Test generating a report"""
        service = ResponseGenerationService(mock_llm_service)
        
        emails = [
            {
                'id': 'email-1',
                'subject': 'Test Subject'
            }
        ]
        
        analytics = {'total_emails': 10, 'total_senders': 5}
        
        result = await service.generate_report(
            query="test query",
            emails=emails,
            analytics=analytics
        )
        
        assert 'report' in result
        assert 'analytics' in result


class TestConversationManager:
    """Tests for conversation manager"""
    
    @pytest.mark.asyncio
    async def test_create_conversation(self):
        """Test creating a conversation"""
        manager = ConversationManager()
        
        conv_id = await manager.create_conversation(
            user_id="user-1",
            initial_query="Hello"
        )
        
        assert conv_id is not None
        assert len(conv_id) > 0
    
    @pytest.mark.asyncio
    async def test_add_exchange(self):
        """Test adding an exchange to conversation"""
        manager = ConversationManager()
        
        conv_id = await manager.create_conversation(user_id="user-1")
        
        exchange = await manager.add_exchange(
            conversation_id=conv_id,
            role='user',
            content='Test message'
        )
        
        assert 'exchange_id' in exchange
        assert exchange['role'] == 'user'
        assert exchange['content'] == 'Test message'
    
    @pytest.mark.asyncio
    async def test_get_conversation_context(self):
        """Test getting conversation context"""
        manager = ConversationManager()
        
        conv_id = await manager.create_conversation(user_id="user-1")
        await manager.add_exchange(conv_id, 'user', 'Query 1')
        await manager.add_exchange(conv_id, 'assistant', 'Response 1')
        
        context = await manager.get_conversation_context(conv_id)
        
        assert len(context) == 2
        assert context[0]['role'] == 'user'
        assert context[1]['role'] == 'assistant'
    
    @pytest.mark.asyncio
    async def test_reset_conversation(self):
        """Test resetting a conversation"""
        manager = ConversationManager()
        
        conv_id = await manager.create_conversation(user_id="user-1")
        await manager.add_exchange(conv_id, 'user', 'Test')
        
        success = await manager.reset_conversation(conv_id)
        
        assert success is True
        
        context = await manager.get_conversation_context(conv_id)
        assert len(context) == 0
    
    @pytest.mark.asyncio
    async def test_delete_conversation(self):
        """Test deleting a conversation"""
        manager = ConversationManager()
        
        conv_id = await manager.create_conversation(user_id="user-1")
        
        success = await manager.delete_conversation(conv_id)
        
        assert success is True
        
        # Try to get deleted conversation
        context = await manager.get_conversation_context(conv_id)
        assert len(context) == 0
    
    @pytest.mark.asyncio
    async def test_get_user_conversations(self):
        """Test getting user conversations"""
        manager = ConversationManager()
        
        await manager.create_conversation(user_id="user-1")
        await manager.create_conversation(user_id="user-1")
        
        conversations = await manager.get_user_conversations("user-1")
        
        assert len(conversations) == 2
    
    @pytest.mark.asyncio
    async def test_cleanup_expired_conversations(self):
        """Test cleaning up expired conversations"""
        manager = ConversationManager(history_length=1)
        
        # Create old conversation
        conv_id = await manager.create_conversation(user_id="user-1")
        
        # Manually set old timestamp
        manager.conversations[conv_id]['last_activity'] = datetime.utcnow() - timedelta(minutes=31)
        
        cleaned = await manager.cleanup_expired_conversations()
        
        assert cleaned == 1


class TestQueryAnalytics:
    """Tests for query analytics service"""
    
    @pytest.mark.asyncio
    async def test_track_query(self):
        """Test tracking a query"""
        analytics = QueryAnalytics()
        
        metric = await analytics.track_query(
            query_id="query-1",
            user_id="user-1",
            query_text="test query",
            query_type="search",
            processing_time_ms=500,
            tokens_used=100,
            cost=0.001,
            result_count=5,
            success=True
        )
        
        assert metric['query_id'] == "query-1"
        assert metric['user_id'] == "user-1"
        assert metric['success'] is True
    
    @pytest.mark.asyncio
    async def test_track_failed_query(self):
        """Test tracking a failed query"""
        analytics = QueryAnalytics()
        
        metric = await analytics.track_query(
            query_id="query-2",
            user_id="user-1",
            query_text="test query",
            query_type="search",
            processing_time_ms=500,
            tokens_used=0,
            cost=0.0,
            result_count=0,
            success=False,
            error="Test error"
        )
        
        assert metric['success'] is False
        assert metric['error'] == "Test error"
    
    @pytest.mark.asyncio
    async def test_get_user_analytics(self):
        """Test getting user analytics"""
        analytics = QueryAnalytics()
        
        # Track some queries
        await analytics.track_query(
            query_id="q1",
            user_id="user-1",
            query_text="query 1",
            query_type="search",
            processing_time_ms=100,
            tokens_used=50,
            cost=0.0005,
            result_count=3,
            success=True
        )
        
        await analytics.track_query(
            query_id="q2",
            user_id="user-1",
            query_text="query 2",
            query_type="summary",
            processing_time_ms=200,
            tokens_used=100,
            cost=0.001,
            result_count=5,
            success=True
        )
        
        user_analytics = await analytics.get_user_analytics("user-1")
        
        assert 'total_queries' in user_analytics
        assert user_analytics['total_queries'] == 2
        assert 'average_processing_time_ms' in user_analytics
    
    @pytest.mark.asyncio
    async def test_get_system_analytics(self):
        """Test getting system analytics"""
        analytics = QueryAnalytics()
        
        # Track queries for multiple users
        await analytics.track_query(
            query_id="q1",
            user_id="user-1",
            query_text="query",
            query_type="search",
            processing_time_ms=100,
            tokens_used=50,
            cost=0.0005,
            result_count=3,
            success=True
        )
        
        await analytics.track_query(
            query_id="q2",
            user_id="user-2",
            query_text="query",
            query_type="search",
            processing_time_ms=150,
            tokens_used=75,
            cost=0.00075,
            result_count=4,
            success=True
        )
        
        system_analytics = await analytics.get_system_analytics()
        
        assert 'total_queries' in system_analytics
        assert 'unique_users' in system_analytics
        assert system_analytics['unique_users'] == 2
    
    @pytest.mark.asyncio
    async def test_get_query_trends(self):
        """Test getting query trends"""
        analytics = QueryAnalytics()
        
        # Track queries over time
        for i in range(10):
            await analytics.track_query(
                query_id=f"q{i}",
                user_id="user-1",
                query_text="test query",
                query_type="search",
                processing_time_ms=100,
                tokens_used=50,
                cost=0.0005,
                result_count=3,
                success=True
            )
        
        trends = await analytics.analytics.get_query_trends(days=30)
        
        assert 'period_days' in trends
        assert 'daily_averages' in trends
        assert 'trend' in trends
    
    @pytest.mark.asyncio
    async def test_get_popular_queries(self):
        """Test getting popular queries"""
        analytics = QueryAnalytics()
        
        # Track multiple queries
        for i in range(5):
            await analytics.track_query(
                query_id=f"q{i}",
                user_id="user-1",
                query_text=f"query {i % 3}",  # 3 unique queries
                query_type="search",
                processing_time_ms=100,
                tokens_used=50,
                cost=0.0005,
                result_count=3,
                success=True
            )
        
        popular = await analytics.analytics.get_popular_queries(limit=5)
        
        assert len(popular) <= 5
        assert all('query' in p['query'] for p in popular)
    
    @pytest.mark.asyncio
    async def test_cleanup_old_metrics(self):
        """Test cleaning up old metrics"""
        analytics = QueryAnalytics()
        
        # Track some queries
        await analytics.track_query(
            query_id="q1",
            user_id="user-1",
            query_text="test",
            query_type="search",
            processing_time_ms=100,
            tokens_used=50,
            cost=0.0005,
            result_count=3,
            success=True
        )
        
        # Cleanup metrics older than 0 days (should remove all)
        removed = await analytics.cleanup_old_metrics(days=0)
        
        assert removed == 1
        assert len(analytics.query_metrics) == 0


class TestQueryService:
    """Tests for main query service"""
    
    @pytest.mark.asyncio
    async def test_process_query(self, mock_llm_service, mock_rag_pipeline):
        """Test processing a query"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        result = await service.process_query(
            user_id="user-1",
            query="Find emails about budget"
            top_k=5
        )
        
        assert 'query_id' in result
        assert 'answer' in result
        assert 'emails' in result
        assert 'total_found' in result
        assert 'metadata' in result
    
    @pytest.mark.asyncio
    async def test_create_conversation(self, mock_llm_service, mock_rag_pipeline):
        """Test creating a conversation"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        conv_id = await service.create_conversation(
            user_id="user-1",
            initial_query="Hello"
        )
        
        assert conv_id is not None
    
    @pytest.mark.asyncio
    async def test_get_conversation_history(self, mock_llm_service, mock_rag_pipeline):
        """Test getting conversation history"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        conv_id = await service.create_conversation(
            user_id="user-1",
            initial_query="Hello"
        )
        
        await service.process_query(
            user_id="user-1",
            query="Find emails",
            conversation_id=conv_id
        )
        
        history = await service.get_conversation_history(conv_id)
        
        assert len(history) > 0
    
    @pytest.mark.asyncio
    async def test_reset_conversation(self, mock_llm_service, mock_rag_pipeline):
        """Test resetting a conversation"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        conv_id = await service.create_conversation(user_id="user-1")
        
        success = await service.reset_conversation(conv_id)
        
        assert success is True
    
    @pytest.mark.asyncio
    async def test_delete_conversation(self, mock_llm_service, mock_rag_pipeline):
        """Test deleting a conversation"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        conv_id = await service.create_conversation(user_id="user-1")
        
        success = await service.delete_conversation(conv_id)
        
        assert success is True
    
    @pytest.mark.asyncio
    async def test_batch_process_queries(self, mock_llm_service, mock_rag_pipeline):
        """Test batch processing queries"""
        service = QueryService(
            llm_service=mock_llm_service,
            rag_pipeline=mock_rag_pipeline
        )
        
        queries = ["query 1", "query 2", "query 3"]
        
        results = await service.batch_process_queries(
            user_id="user-1",
            queries=queries
        )
        
        assert len(results) == 3
        assert all('query' in r for r in results if 'error' not in r)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
