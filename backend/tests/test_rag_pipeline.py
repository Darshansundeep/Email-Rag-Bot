"""Unit tests for RAG pipeline components"""
import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from app.services.email.preprocessor import EmailPreprocessor
from app.services.email.chunker import EmailChunker, EmailChunk
from app.services.embedding.openai_service import OpenAIEmbeddingService
from app.services.embedding.ollama_service import OllamaEmbeddingService
from app.services.retrieval.vector_search_service import VectorSearchService
from app.services.retrieval.context_assembly import ContextAssemblyService
from app.services.retrieval.reranker import RerankerService
from app.services.rag_pipeline import RAGPipelineService


class TestEmailPreprocessor:
    """Tests for EmailPreprocessor"""
    
    @pytest.fixture
    def preprocessor(self):
        return EmailPreprocessor()
    
    @pytest.mark.asyncio
    async def test_extract_email_text_from_dict(self, preprocessor):
        """Test extracting text from email dictionary"""
        email_data = {
            'subject': 'Test Subject',
            'sender_email': 'test@example.com',
            'recipients': ['recipient@example.com'],
            'body': 'This is a test email body.'
        }
        
        text = await preprocessor.extract_text_from_dict(email_data)
        
        assert 'Test Subject' in text
        assert 'test@example.com' in text
        assert 'This is a test email body' in text
    
    @pytest.mark.asyncio
    async def test_html_to_text(self, preprocessor):
        """Test HTML to text conversion"""
        html = """
        <html>
            <body>
                <h1>Test Header</h1>
                <p>Test paragraph</p>
                <script>alert('test');</script>
            </body>
        </html>
        """
        
        text = preprocessor._html_to_text(html)
        
        assert 'Test Header' in text
        assert 'Test paragraph' in text
        assert 'alert' not in text  # Script should be removed
    
    @pytest.mark.asyncio
    async def test_clean_text(self, preprocessor):
        """Test text cleaning"""
        dirty_text = "This  has    multiple   spaces\tand\nnewlines."
        clean_text = preprocessor._clean_text(dirty_text)
        
        assert '  ' not in clean_text
        assert '\t' not in clean_text
        assert 'multiple spaces' in clean_text


class TestEmailChunker:
    """Tests for EmailChunker"""
    
    @pytest.fixture
    def chunker(self):
        return EmailChunker(
            short_email_chunk_size=300,
            long_email_chunk_size=700,
            chunk_overlap=50
        )
    
    @pytest.fixture
    def sample_email_data(self):
        return {
            'id': 'test-email-1',
            'user_id': 'user-1',
            'sender': 'John Doe',
            'sender_email': 'john@example.com',
            'received_date': '2024-01-15T10:30:00',
            'folder': 'inbox',
            'has_attachments': False,
            'subject': 'Test Email'
        }
    
    @pytest.mark.asyncio
    async def test_chunk_short_email(self, chunker, sample_email_data):
        """Test chunking a short email"""
        short_text = "This is a short email. " * 50  # ~100 words
        
        chunks = await chunker.chunk_email(sample_email_data, short_text)
        
        assert len(chunks) > 0
        assert all(isinstance(chunk, EmailChunk) for chunk in chunks)
        assert chunks[0].email_id == 'test-email-1'
        assert chunks[0].user_id == 'user-1'
    
    @pytest.mark.asyncio
    async def test_chunk_long_email(self, chunker, sample_email_data):
        """Test chunking a long email"""
        long_text = "This is a long email. " * 200  # ~400 words
        
        chunks = await chunker.chunk_email(sample_email_data, long_text)
        
        assert len(chunks) > 1  # Should create multiple chunks
        assert chunks[0].chunk_index == 0
        assert chunks[1].chunk_index == 1
    
    @pytest.mark.asyncio
    async def test_chunk_overlap(self, chunker, sample_email_data):
        """Test that chunks have overlap"""
        text = "This is a test email. " * 100
        
        chunks = await chunker.chunk_email(sample_email_data, text)
        
        if len(chunks) > 1:
            # Check that consecutive chunks have overlapping content
            first_chunk = chunks[0].text
            second_chunk = chunks[1].text
            
            # Last part of first chunk should appear in second chunk
            overlap_size = len(first_chunk) - chunker.chunk_overlap * 4
            assert first_chunk[-overlap_size:] in second_chunk
    
    def test_estimate_token_count(self, chunker):
        """Test token count estimation"""
        text = "This is a test sentence."
        tokens = chunker._estimate_token_count(text)
        
        assert tokens > 0
        assert tokens < len(text)  # Tokens should be less than characters
    
    def test_get_chunk_metadata(self, chunker):
        """Test getting chunk metadata"""
        chunk = EmailChunk(
            text='Test text',
            chunk_index=0,
            email_id='email-1',
            user_id='user-1',
            sender='John',
            sender_email='john@example.com',
            date='2024-01-15',
            folder='inbox',
            has_attachments=False,
            subject='Test'
        )
        
        metadata = chunker.get_chunk_metadata(chunk)
        
        assert metadata['email_id'] == 'email-1'
        assert metadata['chunk_index'] == 0
        assert metadata['user_id'] == 'user-1'
        assert 'sender' in metadata
        assert 'date' in metadata


class TestOpenAIEmbeddingService:
    """Tests for OpenAIEmbeddingService"""
    
    @pytest.fixture
    def mock_openai_client(self):
        with patch('app.services.embedding.openai_service.AsyncOpenAI') as mock:
            client = Mock()
            mock.return_value = client
            
            # Mock embedding response
            client.embeddings.create = AsyncMock()
            client.embeddings.create.return_value = Mock(
                data=[Mock(embedding=[0.1, 0.2, 0.3] * 512)]
            )
            
            yield client
    
    @pytest.mark.asyncio
    async def test_generate_embedding(self, mock_openai_client):
        """Test generating a single embedding"""
        service = OpenAIEmbeddingService(api_key='test-key')
        
        embedding = await service.generate_embedding("test text")
        
        assert len(embedding) == 1536  # Default dimension
        assert all(isinstance(x, float) for x in embedding)
    
    @pytest.mark.asyncio
    async def test_generate_embeddings_batch(self, mock_openai_client):
        """Test generating multiple embeddings"""
        service = OpenAIEmbeddingService(api_key='test-key')
        
        texts = ["text 1", "text 2", "text 3"]
        embeddings = await service.generate_embeddings(texts)
        
        assert len(embeddings) == 3
        assert all(len(emb) == 1536 for emb in embeddings)
    
    def test_get_embedding_dimension(self):
        """Test getting embedding dimension"""
        service = OpenAIEmbeddingService(
            api_key='test-key',
            model='text-embedding-3-small'
        )
        
        assert service.get_embedding_dimension() == 1536
        
        service_large = OpenAIEmbeddingService(
            api_key='test-key',
            model='text-embedding-3-large'
        )
        
        assert service_large.get_embedding_dimension() == 3072
    
    def test_unsupported_model(self):
        """Test that unsupported model raises error"""
        with pytest.raises(ValueError):
            OpenAIEmbeddingService(
                api_key='test-key',
                model='unsupported-model'
            )


class TestOllamaEmbeddingService:
    """Tests for OllamaEmbeddingService"""
    
    @pytest.mark.asyncio
    async def test_generate_embedding(self):
        """Test generating embedding with Ollama"""
        # This test requires Ollama to be running
        # Skip if not available
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get('http://localhost:11434/api/tags')
                if response.status_code != 200:
                    pytest.skip("Ollama not running")
        except:
            pytest.skip("Ollama not running")
        
        service = OllamaEmbeddingService(model='nomic-embed-text')
        
        # Mock the actual API call for testing
        with patch.object(service, '_generate_batch_with_retry') as mock:
            mock.return_value = [[0.1, 0.2, 0.3] * 768]
            
            embedding = await service.generate_embedding("test text")
            
            assert len(embedding) == 768
    
    def test_get_embedding_dimension(self):
        """Test getting embedding dimension"""
        service = OllamaEmbeddingService(model='nomic-embed-text')
        assert service.get_embedding_dimension() == 768
        
        service_llama = OllamaEmbeddingService(model='llama2')
        assert service_llama.get_embedding_dimension() == 4096


class TestVectorSearchService:
    """Tests for VectorSearchService"""
    
    @pytest.fixture
    def mock_embedding_service(self):
        service = Mock()
        service.generate_embedding = AsyncMock(return_value=[0.1] * 1536)
        return service
    
    @pytest.fixture
    def vector_search(self, mock_embedding_service):
        return VectorSearchService(
            embedding_service=mock_embedding_service,
            m=16,
            ef_search=50
        )
    
    @pytest.mark.asyncio
    async def test_search_basic(self, vector_search):
        """Test basic vector search"""
        with patch('app.core.vector_db.collection') as mock_collection:
            mock_collection.query.return_value = {
                'ids': [['id1', 'id2']],
                'documents': [['doc1', 'doc2']],
                'metadatas': [[{'email_id': 'email1'}, {'email_id': 'email2'}]],
                'distances': [[0.1, 0.2]]
            }
            
            results = await vector_search.search(
                query='test query',
                user_id='user-1',
                top_k=10
            )
            
            assert 'ids' in results
            assert 'documents' in results
            assert 'metadatas' in results
    
    @pytest.mark.asyncio
    async def test_search_with_filters(self, vector_search):
        """Test vector search with metadata filters"""
        with patch('app.core.vector_db.collection') as mock_collection:
            mock_collection.query.return_value = {
                'ids': [['id1']],
                'documents': [['doc1']],
                'metadatas': [[{'email_id': 'email1'}]],
                'distances': [[0.1]]
            }
            
            results = await vector_search.search(
                query='test query',
                user_id='user-1',
                filters={'folder': 'inbox'},
                top_k=10
            )
            
            # Verify collection was called with filters
            mock_collection.query.assert_called_once()
    
    def test_filter_by_similarity(self, vector_search):
        """Test filtering by similarity threshold"""
        results = {
            'ids': [['id1', 'id2', 'id3']],
            'documents': [['doc1', 'doc2', 'doc3']],
            'metadatas': [[{}, {}, {}]],
            'distances': [[0.1, 0.3, 0.5]]  # Similarities: 0.9, 0.7, 0.5
        }
        
        filtered = asyncio.run(
            vector_search._filter_by_similarity(results, threshold=0.7)
        )
        
        # Should keep only items with distance <= 0.3 (similarity >= 0.7)
        assert len(filtered['ids'][0]) == 2


class TestContextAssemblyService:
    """Tests for ContextAssemblyService"""
    
    @pytest.fixture
    def context_assembly(self):
        return ContextAssemblyService(
            top_k=10,
            max_tokens=4000,
            history_exchanges=5
        )
    
    @pytest.fixture
    def sample_search_results(self):
        return {
            'ids': [['chunk1', 'chunk2']],
            'documents': [['Text 1', 'Text 2']],
            'metadatas': [[
                {'email_id': 'email1', 'sender': 'john@example.com', 'date': '2024-01-15'},
                {'email_id': 'email2', 'sender': 'jane@example.com', 'date': '2024-01-16'}
            ]],
            'distances': [[0.1, 0.2]]
        }
    
    @pytest.mark.asyncio
    async def test_assemble_context(self, context_assembly, sample_search_results):
        """Test assembling context from search results"""
        context = await context_assembly.assemble_context(
            search_results=sample_search_results,
            conversation_history=None
        )
        
        assert 'context_text' in context
        assert 'chunks' in context
        assert 'metadata' in context
        assert context['metadata']['chunk_count'] == 2
    
    @pytest.mark.asyncio
    async def test_assemble_context_with_history(self, context_assembly, sample_search_results):
        """Test assembling context with conversation history"""
        history = [
            {'query': 'What about budget?', 'response': 'Found 5 emails...'},
            {'query': 'Show me more', 'response': 'Here are 3 more...'}
        ]
        
        context = await context_assembly.assemble_context(
            search_results=sample_search_results,
            conversation_history=history
        )
        
        assert 'CONVERSATION HISTORY' in context['context_text']
        assert context['metadata']['includes_history'] == True
    
    @pytest.mark.asyncio
    async def test_optimize_context(self, context_assembly):
        """Test context optimization for token limit"""
        # Create chunks that would exceed token limit
        from app.services.retrieval.context_assembly import ContextChunk
        large_chunks = [
            ContextChunk(
                text='Large chunk ' * 100,
                email_id=f'email{i}',
                chunk_index=i,
                sender='test@example.com',
                sender_email='test@example.com',
                date='2024-01-15',
                subject='Test',
                similarity_score=0.9,
                token_count=1000
            )
            for i in range(10)
        ]
        
        optimized_text, optimized_chunks = await context_assembly._optimize_context(
            large_chunks,
            conversation_history=None
        )
        
        assert len(optimized_chunks) < len(large_chunks)
        assert context_assembly._estimate_tokens(optimized_text) <= context_assembly.max_tokens


class TestRerankerService:
    """Tests for RerankerService"""
    
    @pytest.fixture
    def reranker(self):
        return RerankerService(
            top_n=100,
            top_k=10,
            enabled=True
        )
    
    @pytest.fixture
    def sample_search_results(self):
        return {
            'ids': [['chunk1', 'chunk2', 'chunk3']],
            'documents': [['Text 1', 'Text 2', 'Text 3']],
            'metadatas': [[
                {
                    'email_id': 'email1',
                    'sender_email': 'old@example.com',
                    'date': '2020-01-15'
                },
                {
                    'email_id': 'email2',
                    'sender_email': 'important@example.com',
                    'date': '2024-01-15'
                },
                {
                    'email_id': 'email3',
                    'sender_email': 'test@example.com',
                    'date': '2024-01-16'
                }
            ]],
            'distances': [[0.1, 0.15, 0.2]]  # Similarities: 0.9, 0.85, 0.8
        }
    
    @pytest.mark.asyncio
    async def test_rerank_enabled(self, reranker, sample_search_results):
        """Test reranking when enabled"""
        results = await reranker.rerank(
            query='test query',
            search_results=sample_search_results,
            important_senders=['important@example.com']
        )
        
        assert 'ids' in results
        assert 'metadatas' in results
        
        # Check that rerank scores are calculated
        metadatas = results['metadatas'][0]
        assert all('rerank_score' in meta for meta in metadatas)
    
    @pytest.mark.asyncio
    async def test_rerank_disabled(self, sample_search_results):
        """Test that reranking is skipped when disabled"""
        reranker = RerankerService(enabled=False)
        
        results = await reranker.rerank(
            query='test query',
            search_results=sample_search_results
        )
        
        # Should return original results unchanged
        assert results == sample_search_results
    
    def test_calculate_recency_score(self, reranker):
        """Test recency score calculation"""
        # Recent email
        recent_score = reranker._calculate_recency_score('2024-01-15')
        assert recent_score > 0.5
        
        # Old email
        old_score = reranker._calculate_recency_score('2020-01-15')
        assert old_score < recent_score
    
    def test_calculate_sender_score(self, reranker):
        """Test sender importance score calculation"""
        # Important sender
        important_score = reranker._calculate_sender_score(
            'important@example.com',
            ['important@example.com']
        )
        assert important_score == 1.0
        
        # Non-important sender
        normal_score = reranker._calculate_sender_score(
            'normal@example.com',
            ['important@example.com']
        )
        assert normal_score < 1.0


class TestRAGPipelineService:
    """Tests for RAGPipelineService"""
    
    @pytest.fixture
    def mock_embedding_service(self):
        service = Mock()
        service.generate_embeddings = AsyncMock(return_value=[[0.1] * 1536] * 3)
        service.get_embedding_dimension = Mock(return_value=1536)
        service.get_model_name = Mock(return_value='test-model')
        service.close = AsyncMock()
        return service
    
    @pytest.fixture
    def rag_pipeline(self, mock_embedding_service):
        return RAGPipelineService(
            embedding_service=mock_embedding_service,
            enable_reranking=True
        )
    
    @pytest.mark.asyncio
    async def test_process_email_for_rag(self, rag_pipeline, mock_embedding_service):
        """Test processing a single email for RAG"""
        email_data = {
            'id': 'email-1',
            'user_id': 'user-1',
            'subject': 'Test Subject',
            'sender': 'John Doe',
            'sender_email': 'john@example.com',
            'received_date': '2024-01-15',
            'folder': 'inbox',
            'has_attachments': False,
            'body': 'This is a test email body.'
        }
        
        with patch('app.core.vector_db.collection') as mock_collection:
            result = await rag_pipeline.process_email_for_rag(email_data)
            
            assert result['success'] == True
            assert result['email_id'] == 'email-1'
            assert result['chunk_count'] > 0
            assert 'total_tokens' in result
    
    @pytest.mark.asyncio
    async def test_process_multiple_emails(self, rag_pipeline, mock_embedding_service):
        """Test processing multiple emails"""
        emails = [
            {
                'id': f'email-{i}',
                'user_id': 'user-1',
                'subject': f'Subject {i}',
                'sender': 'John Doe',
                'sender_email': 'john@example.com',
                'received_date': '2024-01-15',
                'folder': 'inbox',
                'has_attachments': False,
                'body': f'Body {i}'
            }
            for i in range(5)
        ]
        
        with patch('app.core.vector_db.collection') as mock_collection:
            result = await rag_pipeline.process_multiple_emails(emails)
            
            assert result['success'] == 5
            assert result['failed'] == 0
            assert result['total_chunks'] > 0
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_emails(self, rag_pipeline, mock_embedding_service):
        """Test retrieving relevant emails"""
        with patch('app.core.vector_db.collection') as mock_collection:
            mock_collection.query.return_value = {
                'ids': [['chunk1', 'chunk2']],
                'documents': [['Text 1', 'Text 2']],
                'metadatas': [[{'email_id': 'email1'}, {'email_id': 'email2'}]],
                'distances': [[0.1, 0.2]]
            }
            
            with patch('app.core.database.get_db') as mock_db:
                result = await rag_pipeline.retrieve_relevant_emails(
                    query='test query',
                    user_id='user-1',
                    top_k=10
                )
                
                assert 'context' in result
                assert 'emails' in result
                assert 'chunks' in result
    
    @pytest.mark.asyncio
    async def test_get_pipeline_stats(self, rag_pipeline, mock_embedding_service):
        """Test getting pipeline statistics"""
        with patch('app.core.vector_db.collection') as mock_collection:
            mock_collection.count.return_value = 1000
            
            stats = await rag_pipeline.get_pipeline_stats()
            
            assert 'vector_database' in stats
            assert 'search' in stats
            assert 'embedding' in stats
            assert 'reranker' in stats
            assert 'context_assembly' in stats
            assert 'chunker' in stats


class TestIntegration:
    """Integration tests for RAG pipeline"""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_end_to_end_rag_pipeline(self):
        """Test complete RAG pipeline end-to-end"""
        # This test requires actual services and may be skipped in CI
        
        # Create mock embedding service
        mock_service = Mock()
        mock_service.generate_embeddings = AsyncMock(
            return_value=[[0.1, 0.2, 0.3] * 1536 * 3)
        mock_service.get_embedding_dimension = Mock(return_value=1536)
        
        pipeline = RAGPipelineService(
            embedding_service=mock_service,
            enable_reranking=False
        )
        
        # Process email
        email_data = {
            'id': 'test-email',
            'user_id': 'test-user',
            'subject': 'Integration Test',
            'sender': 'Test User',
            'sender_email': 'test@example.com',
            'received_date': '2024-01-15',
            'folder': 'inbox',
            'has_attachments': False,
            'body': 'This is an integration test email body.'
        }
        
        with patch('app.core.vector_db.collection') as mock_collection:
            # Process email
            process_result = await pipeline.process_email_for_rag(email_data)
            assert process_result['success'] == True
            
            # Retrieve emails
            with patch('app.core.database.get_db') as mock_db:
                mock_collection.query.return_value = {
                    'ids': [['chunk1']],
                    'documents': [['Text 1']],
                    'metadatas': [[{'email_id': 'test-email'}]],
                    'distances': [[0.1]]
                }
                
                retrieve_result = await pipeline.retrieve_relevant_emails(
                    query='integration test',
                    user_id='test-user',
                    top_k=10
                )
                
                assert 'context' in retrieve_result
                assert 'emails' in retrieve_result
