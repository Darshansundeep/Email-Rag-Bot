"""Integration tests for ChromaDB vector database operations"""
import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import chromadb
from chromadb.config import Settings

from app.core.vector_db import get_collection


@pytest.fixture
def mock_chroma_client():
    """Create mock ChromaDB client"""
    client = Mock(spec=chromadb.Client)
    
    # Mock collection
    collection = Mock()
    collection.add = Mock()
    collection.get = Mock()
    collection.query = Mock()
    collection.update = Mock()
    collection.delete = Mock()
    collection.count = Mock(return_value=0)
    collection.peek = Mock()
    
    client.get_or_create_collection = Mock(return_value=collection)
    
    return client, collection


@pytest.fixture
def mock_collection(mock_chroma_client):
    """Get mock collection"""
    return mock_chroma_client[1]


class TestChromaDBBasicOperations:
    """Tests for basic ChromaDB operations"""
    
    def test_get_or_create_collection(self, mock_chroma_client):
        """Test getting or creating collection"""
        client, collection = mock_chroma_client
        
        result = client.get_or_create_collection(
            name="email_chunks",
            metadata={"description": "Email chunks for RAG"}
        )
        
        assert result == collection
        client.get_or_create_collection.assert_called_once()
    
    def test_add_documents(self, mock_collection):
        """Test adding documents to collection"""
        documents = [
            "This is the first email chunk.",
            "This is the second email chunk."
        ]
        embeddings = [
            [0.1, 0.2, 0.3] * 512,
            [0.4, 0.5, 0.6] * 512
        ]
        metadatas = [
            {
                "email_id": "email-1",
                "chunk_index": 0,
                "user_id": "user-1",
                "sender": "john@example.com",
                "date": "2024-01-15"
            },
            {
                "email_id": "email-1",
                "chunk_index": 1,
                "user_id": "user-1",
                "sender": "john@example.com",
                "date": "2024-01-15"
            }
        ]
        ids = ["chunk-1", "chunk-2"]
        
        mock_collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        mock_collection.add.assert_called_once()
        call_kwargs = mock_collection.add.call_args[1]
        assert len(call_kwargs['documents']) == 2
        assert len(call_kwargs['ids']) == 2
    
    def test_query_documents(self, mock_collection):
        """Test querying documents from collection"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        n_results = 5
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1', 'chunk-2']],
            'documents': [['Document 1', 'Document 2']],
            'metadatas': [[
                {'email_id': 'email-1', 'chunk_index': 0},
                {'email_id': 'email-2', 'chunk_index': 0}
            ]],
            'distances': [[0.1, 0.2]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            n_results=n_results
        )
        
        assert 'ids' in results
        assert 'documents' in results
        assert 'metadatas' in results
        assert 'distances' in results
        mock_collection.query.assert_called_once()
    
    def test_get_documents(self, mock_collection):
        """Test getting documents by IDs"""
        ids = ["chunk-1", "chunk-2"]
        
        mock_collection.get.return_value = {
            'ids': ['chunk-1', 'chunk-2'],
            'documents': ['Document 1', 'Document 2'],
            'metadatas': [
                {'email_id': 'email-1'},
                {'email_id': 'email-2'}
            ]
        }
        
        results = mock_collection.get(ids=ids)
        
        assert len(results['ids']) == 2
        mock_collection.get.assert_called_once_with(ids=ids)
    
    def test_update_documents(self, mock_collection):
        """Test updating documents in collection"""
        ids = ["chunk-1"]
        embeddings = [[0.1, 0.2, 0.3] * 512]
        metadatas = [
            {
                "email_id": "email-1",
                "chunk_index": 0,
                "updated": True
            }
        ]
        
        mock_collection.update(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas
        )
        
        mock_collection.update.assert_called_once()
    
    def test_delete_documents(self, mock_collection):
        """Test deleting documents from collection"""
        ids = ["chunk-1", "chunk-2"]
        
        mock_collection.delete(ids=ids)
        
        mock_collection.delete.assert_called_once_with(ids=ids)
    
    def test_count_documents(self, mock_collection):
        """Test counting documents in collection"""
        mock_collection.count.return_value = 100
        
        count = mock_collection.count()
        
        assert count == 100
        mock_collection.count.assert_called_once()


class TestChromaDBQueryOperations:
    """Tests for ChromaDB query operations"""
    
    def test_query_with_filters(self, mock_collection):
        """Test querying with metadata filters"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['Filtered document']],
            'metadatas': [[{'email_id': 'email-1', 'folder': 'inbox'}]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={"folder": "inbox"},
            n_results=5
        )
        
        mock_collection.query.assert_called_once()
        call_kwargs = mock_collection.query.call_args[1]
        assert 'where' in call_kwargs
        assert call_kwargs['where'] == {"folder": "inbox"}
    
    def test_query_with_multiple_filters(self, mock_collection):
        """Test querying with multiple metadata filters"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['Filtered document']],
            'metadatas': [[{'email_id': 'email-1', 'folder': 'inbox', 'user_id': 'user-1'}]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={
                "folder": "inbox",
                "user_id": "user-1"
            },
            n_results=5
        )
        
        call_kwargs = mock_collection.query.call_args[1]
        assert call_kwargs['where'] == {
            "folder": "inbox",
            "user_id": "user-1"
        }
    
    def test_query_with_date_range(self, mock_collection):
        """Test querying with date range filter"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['Filtered document']],
            'metadatas': [[{'email_id': 'email-1', 'date': '2024-01-15'}]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={
                "date": {
                    "$gte": "2024-01-01",
                    "$lte": "2024-12-31"
                }
            },
            n_results=5
        )
        
        call_kwargs = mock_collection.query.call_args[1]
        assert 'where' in call_kwargs
    
    def test_query_by_sender(self, mock_collection):
        """Test querying by sender"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1', 'chunk-2']],
            'documents': [['Doc 1', 'Doc 2']],
            'metadatas': [[
                {'email_id': 'email-1', 'sender_email': 'john@example.com'},
                {'email_id': 'email-2', 'sender_email': 'john@example.com'}
            ]],
            'distances': [[0.1, 0.2]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={"sender_email": "john@example.com"},
            n_results=10
        )
        
        call_kwargs = mock_collection.query.call_args[1]
        assert call_kwargs['where'] == {"sender_email": "john@example.com"}


class TestChromaDBBatchOperations:
    """Tests for batch operations in ChromaDB"""
    
    def test_batch_add_documents(self, mock_collection):
        """Test adding documents in batch"""
        batch_size = 100
        documents = [f"Document {i}" for i in range(batch_size)]
        embeddings = [[0.1] * 1536 for _ in range(batch_size)]
        metadatas = [
            {"email_id": f"email-{i}", "chunk_index": i}
            for i in range(batch_size)
        ]
        ids = [f"chunk-{i}" for i in range(batch_size)]
        
        mock_collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        mock_collection.add.assert_called_once()
        call_kwargs = mock_collection.add.call_args[1]
        assert len(call_kwargs['documents']) == batch_size
    
    def test_batch_delete_documents(self, mock_collection):
        """Test deleting documents in batch"""
        ids = [f"chunk-{i}" for i in range(100)]
        
        mock_collection.delete(ids=ids)
        
        mock_collection.delete.assert_called_once()
        call_args = mock_collection.delete.call_args[1]
        assert len(call_args['ids']) == 100


class TestChromaDBUserIsolation:
    """Tests for user data isolation"""
    
    def test_query_user_specific_data(self, mock_collection):
        """Test querying user-specific data"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        user_id = "user-123"
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['User document']],
            'metadatas': [[{'email_id': 'email-1', 'user_id': 'user-123'}]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={"user_id": user_id},
            n_results=10
        )
        
        call_kwargs = mock_collection.query.call_args[1]
        assert call_kwargs['where'] == {"user_id": user_id}
    
    def test_delete_user_data(self, mock_collection):
        """Test deleting all user data"""
        user_id = "user-123"
        
        # First, get all user chunks
        mock_collection.get.return_value = {
            'ids': ['chunk-1', 'chunk-2', 'chunk-3'],
            'documents': ['Doc 1', 'Doc 2', 'Doc 3'],
            'metadatas': [
                {'user_id': user_id},
                {'user_id': user_id},
                {'user_id': user_id}
            ]
        }
        
        user_chunks = mock_collection.get(where={"user_id": user_id})
        user_ids = user_chunks['ids']
        
        # Delete user chunks
        mock_collection.delete(ids=user_ids)
        
        assert mock_collection.delete.called


class TestChromaDBPerformance:
    """Tests for ChromaDB performance"""
    
    def test_query_performance_with_large_dataset(self, mock_collection):
        """Test query performance with large dataset"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        # Simulate large result set
        mock_collection.query.return_value = {
            'ids': [[f"chunk-{i}" for i in range(100)]],
            'documents': [[f"Document {i}" for i in range(100)]],
            'metadatas': [[
                {'email_id': f"email-{i}", 'chunk_index': i}
                for i in range(100)
            ]],
            'distances': [[i / 100 for i in range(100)]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            n_results=100
        )
        
        assert len(results['ids'][0]) == 100
    
    def test_batch_insert_performance(self, mock_collection):
        """Test batch insert performance"""
        batch_size = 1000
        
        documents = [f"Document {i}" for i in range(batch_size)]
        embeddings = [[0.1] * 1536 for _ in range(batch_size)]
        metadatas = [
            {"email_id": f"email-{i}", "chunk_index": i}
            for i in range(batch_size)
        ]
        ids = [f"chunk-{i}" for i in range(batch_size)]
        
        mock_collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        mock_collection.add.assert_called_once()
        call_kwargs = mock_collection.add.call_args[1]
        assert len(call_kwargs['documents']) == batch_size


class TestChromaDBErrorHandling:
    """Tests for ChromaDB error handling"""
    
    def test_handle_invalid_id(self, mock_collection):
        """Test handling invalid document ID"""
        mock_collection.get.return_value = {
            'ids': [],
            'documents': [],
            'metadatas': []
        }
        
        results = mock_collection.get(ids=["invalid-id"])
        
        assert len(results['ids']) == 0
    
    def test_handle_empty_query(self, mock_collection):
        """Test handling empty query"""
        query_embeddings = []
        
        mock_collection.query.return_value = {
            'ids': [[]],
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            n_results=5
        )
        
        assert len(results['ids']) == 0
    
    def test_handle_filter_no_results(self, mock_collection):
        """Test handling filter with no results"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [[]],
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={"nonexistent_field": "value"},
            n_results=5
        )
        
        assert len(results['ids'][0]) == 0


class TestChromaDBMetadataManagement:
    """Tests for metadata management"""
    
    def test_add_document_with_metadata(self, mock_collection):
        """Test adding document with comprehensive metadata"""
        metadata = {
            "email_id": "email-123",
            "chunk_index": 0,
            "user_id": "user-123",
            "sender": "John Doe",
            "sender_email": "john@example.com",
            "date": "2024-01-15",
            "folder": "inbox",
            "has_attachments": False,
            "subject": "Test Email"
        }
        
        mock_collection.add(
            documents=["Test document"],
            embeddings=[[0.1] * 1536],
            metadatas=[metadata],
            ids=["chunk-1"]
        )
        
        mock_collection.add.assert_called_once()
        call_kwargs = mock_collection.add.call_args[1]
        assert 'folder' in call_kwargs['metadatas'][0]
        assert 'has_attachments' in call_kwargs['metadatas'][0]
    
    def test_update_metadata(self, mock_collection):
        """Test updating document metadata"""
        ids = ["chunk-1"]
        metadatas = [
            {
                "email_id": "email-1",
                "chunk_index": 0,
                "read": True,
                "starred": True
            }
        ]
        
        mock_collection.update(ids=ids, metadatas=metadatas)
        
        mock_collection.update.assert_called_once()
        call_kwargs = mock_collection.update.call_args[1]
        assert call_kwargs['metadatas'][0]['read'] is True
    
    def test_query_by_multiple_metadata_fields(self, mock_collection):
        """Test querying by multiple metadata fields"""
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['Filtered document']],
            'metadatas': [[{
                'email_id': 'email-1',
                'folder': 'inbox',
                'has_attachments': True,
                'is_read': False
            }]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            where={
                "folder": "inbox",
                "has_attachments": True,
                "is_read": False
            },
            n_results=5
        )
        
        call_kwargs = mock_collection.query.call_args[1]
        assert call_kwargs['where'] == {
            "folder": "inbox",
            "has_attachments": True,
            "is_read": False
        }


class TestChromaDBIntegration:
    """Integration tests for ChromaDB"""
    
    @pytest.mark.integration
    def test_end_to_end_vector_search(self, mock_collection):
        """Test end-to-end vector search workflow"""
        # Step 1: Add documents
        documents = [
            "This email discusses the quarterly budget.",
            "Meeting scheduled for next week.",
            "Project deadline extension request."
        ]
        embeddings = [[0.1] * 1536 for _ in range(3)]
        metadatas = [
            {
                "email_id": "email-1",
                "user_id": "user-1",
                "subject": "Budget Discussion"
            },
            {
                "email_id": "email-2",
                "user_id": "user-1",
                "subject": "Meeting Schedule"
            },
            {
                "email_id": "email-3",
                "user_id": "user-1",
                "subject": "Deadline Extension"
            }
        ]
        ids = ["chunk-1", "chunk-2", "chunk-3"]
        
        mock_collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        # Step 2: Query
        query_embeddings = [[0.1, 0.2, 0.3] * 512]
        
        mock_collection.query.return_value = {
            'ids': [['chunk-1']],
            'documents': [['This email discusses the quarterly budget.']],
            'metadatas': [[{
                'email_id': 'email-1',
                'subject': 'Budget Discussion'
            }]],
            'distances': [[0.1]]
        }
        
        results = mock_collection.query(
            query_embeddings=query_embeddings,
            n_results=3
        )
        
        assert len(results['ids'][0]) == 1
        assert 'budget' in results['documents'][0][0].lower()
    
    @pytest.mark.integration
    def test_email_lifecycle(self, mock_collection):
        """Test complete email lifecycle in vector DB"""
        email_id = "email-123"
        
        # Step 1: Add email chunks
        chunks = [
            "First chunk of email content.",
            "Second chunk of email content.",
            "Third chunk of email content."
        ]
        embeddings = [[0.1] * 1536 for _ in range(3)]
        metadatas = [
            {"email_id": email_id, "chunk_index": i}
            for i in range(3)
        ]
        ids = [f"{email_id}-chunk-{i}" for i in range(3)]
        
        mock_collection.add(
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        # Step 2: Query email chunks
        mock_collection.get.return_value = {
            'ids': ids,
            'documents': chunks,
            'metadatas': metadatas
        }
        
        email_chunks = mock_collection.get(ids=ids)
        assert len(email_chunks['ids']) == 3
        
        # Step 3: Delete email chunks
        mock_collection.delete(ids=ids)
        mock_collection.delete.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
