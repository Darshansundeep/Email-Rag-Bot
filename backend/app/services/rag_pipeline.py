"""RAG pipeline orchestrator service"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.services.email.preprocessor import EmailPreprocessor
from app.services.email.chunker import EmailChunker, EmailChunk
from app.services.embedding import EmbeddingFactory, BaseEmbeddingService
from app.services.retrieval import VectorSearchService, ContextAssemblyService, RerankerService
from app.core.vector_db import VectorDBService
from app.core.database import get_db
from app.models.email import Email

logger = logging.getLogger(__name__)


class RAGPipelineService:
    """Orchestrates the complete RAG pipeline for email processing and retrieval"""
    
    def __init__(
        self,
        embedding_service: BaseEmbeddingService,
        enable_reranking: bool = True
    ):
        """
        Initialize RAG pipeline service
        
        Args:
            embedding_service: Embedding service instance
            enable_reranking: Whether to enable reranking
        """
        self.embedding_service = embedding_service
        
        # Initialize components
        self.preprocessor = EmailPreprocessor()
        self.chunker = EmailChunker()
        self.vector_search = VectorSearchService(embedding_service)
        self.context_assembly = ContextAssemblyService()
        self.reranker = RerankerService(enabled=enable_reranking)
        
        logger.info("RAG pipeline service initialized")
    
    async def process_email_for_rag(
        self,
        email_data: Dict[str, Any],
        raw_email: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """
        Process a single email for RAG (extract, chunk, embed, store)
        
        Args:
            email_data: Email metadata dictionary
            raw_email: Optional raw email bytes
            
        Returns:
            Processing result with statistics
        """
        try:
            # Step 1: Extract text
            if raw_email:
                extracted = await self.preprocessor.extract_email_text(
                    raw_email,
                    email_data
                )
            else:
                extracted = {
                    'full_text': await self.preprocessor.extract_text_from_dict(email_data),
                    'subject': email_data.get('subject', ''),
                    'sender': email_data.get('sender', ''),
                    'sender_email': email_data.get('sender_email', ''),
                    'date': email_data.get('received_date', ''),
                    'folder': email_data.get('folder', 'inbox')
                }
            
            # Step 2: Chunk email
            chunks = await self.chunker.chunk_email(
                email_data,
                extracted['full_text']
            )
            
            if not chunks:
                logger.warning(f"No chunks generated for email {email_data.get('id')}")
                return {
                    'success': False,
                    'email_id': email_data.get('id'),
                    'message': 'No chunks generated'
                }
            
            # Step 3: Generate embeddings
            texts = [chunk.text for chunk in chunks]
            embeddings = await self.embedding_service.generate_embeddings(texts)
            
            if len(embeddings) != len(chunks):
                logger.error(
                    f"Embedding count mismatch: {len(embeddings)} vs {len(chunks)}"
                )
                return {
                    'success': False,
                    'email_id': email_data.get('id'),
                    'message': 'Embedding generation failed'
                }
            
            # Step 4: Store in vector database
            ids = [
                f"{email_data.get('id')}_chunk_{chunk.chunk_index}"
                for chunk in chunks
            ]
            metadatas = [
                self.chunker.get_chunk_metadata(chunk)
                for chunk in chunks
            ]
            
            await VectorDBService.add_embeddings(
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas
            )
            
            # Return success result
            return {
                'success': True,
                'email_id': email_data.get('id'),
                'chunk_count': len(chunks),
                'total_tokens': sum(chunk.token_count or 0 for chunk in chunks),
                'embedding_dimension': self.embedding_service.get_embedding_dimension(),
                'processed_at': datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error processing email for RAG: {e}")
            return {
                'success': False,
                'email_id': email_data.get('id'),
                'message': str(e)
            }
    
    async def process_multiple_emails(
        self,
        emails: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process multiple emails for RAG
        
        Args:
            emails: List of email data dictionaries
            
        Returns:
            Batch processing result
        """
        results = {
            'success': 0,
            'failed': 0,
            'total_chunks': 0,
            'total_tokens': 0,
            'errors': []
        }
        
        for email_data in emails:
            result = await self.process_email_for_rag(email_data)
            
            if result['success']:
                results['success'] += 1
                results['total_chunks'] += result['chunk_count']
                results['total_tokens'] += result['total_tokens']
            else:
                results['failed'] += 1
                results['errors'].append({
                    'email_id': email_data.get('id'),
                    'error': result.get('message', 'Unknown error')
                })
        
        logger.info(
            f"Batch processing complete: {results['success']} success, "
            f"{results['failed']} failed, "
            f"{results['total_chunks']} total chunks"
        )
        
        return results
    
    async def update_email_embeddings(
        self,
        email_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update embeddings for an existing email
        
        Args:
            email_data: Email metadata dictionary
            
        Returns:
            Update result
        """
        try:
            # Delete existing embeddings
            email_id = email_data.get('id')
            await VectorDBService.delete_by_email_id(email_id)
            
            # Process email again
            result = await self.process_email_for_rag(email_data)
            
            return result
        
        except Exception as e:
            logger.error(f"Error updating email embeddings: {e}")
            return {
                'success': False,
                'email_id': email_data.get('id'),
                'message': str(e)
            }
    
    async def retrieve_relevant_emails(
        self,
        query: str,
        user_id: str,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 10,
        enable_reranking: bool = True,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Retrieve relevant emails for a query
        
        Args:
            query: User query text
            user_id: User ID
            filters: Optional metadata filters
            top_k: Number of results to return
            enable_reranking: Whether to enable reranking
            conversation_history: Optional conversation history
            
        Returns:
            Retrieval results with context
        """
        try:
            # Step 1: Vector search
            search_results = await self.vector_search.search(
                query=query,
                user_id=user_id,
                filters=filters,
                top_k=100 if enable_reranking else top_k
            )
            
            # Step 2: Reranking (optional)
            if enable_reranking and self.reranker.enabled:
                search_results = await self.reranker.rerank(
                    query=query,
                    search_results=search_results
                )
            
            # Step 3: Context assembly
            context = await self.context_assembly.assemble_context(
                search_results=search_results,
                conversation_history=conversation_history
            )
            
            # Step 4: Get email details
            email_ids = context['metadata']['email_ids']
            email_details = await self._get_email_details(email_ids, user_id)
            
            return {
                'query': query,
                'context': context['context_text'],
                'chunks': context['chunks'],
                'emails': email_details,
                'metadata': context['metadata'],
                'reranking_enabled': enable_reranking
            }
        
        except Exception as e:
            logger.error(f"Error retrieving relevant emails: {e}")
            raise
    
    async def _get_email_details(
        self,
        email_ids: List[str],
        user_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get email details from database
        
        Args:
            email_ids: List of email IDs
            user_id: User ID
            
        Returns:
            List of email detail dictionaries
        """
        try:
            async with get_db() as db:
                emails = await db.query(Email).filter(
                    Email.id.in_(email_ids),
                    Email.user_id == user_id
                ).all()
                
                return [
                    {
                        'id': str(email.id),
                        'subject': email.subject,
                        'sender': email.sender,
                        'sender_email': email.sender_email,
                        'received_date': email.received_date.isoformat() if email.received_date else '',
                        'folder': email.folder,
                        'has_attachments': email.has_attachments,
                        'attachment_count': email.attachment_count
                    }
                    for email in emails
                ]
        
        except Exception as e:
            logger.error(f"Error getting email details: {e}")
            return []
    
    async def get_pipeline_stats(self) -> Dict[str, Any]:
        """
        Get RAG pipeline statistics
        
        Returns:
            Statistics dictionary
        """
        # Get vector DB stats
        db_stats = await VectorDBService.get_collection_stats()
        
        # Get search stats
        search_stats = self.vector_search.get_search_stats()
        
        # Get embedding service info
        embedding_info = {
            'provider': self.embedding_service.__class__.__name__,
            'model': self.embedding_service.get_model_name(),
            'dimension': self.embedding_service.get_embedding_dimension()
        }
        
        # Get reranker info
        reranker_info = {
            'enabled': self.reranker.enabled,
            'top_n': self.reranker.top_n,
            'top_k': self.reranker.top_k
        }
        
        return {
            'vector_database': db_stats,
            'search': search_stats,
            'embedding': embedding_info,
            'reranker': reranker_info,
            'context_assembly': {
                'top_k': self.context_assembly.top_k,
                'max_tokens': self.context_assembly.max_tokens
            },
            'chunker': {
                'short_chunk_size': self.chunker.short_email_chunk_size,
                'long_chunk_size': self.chunker.long_email_chunk_size,
                'overlap': self.chunker.chunk_overlap
            }
        }
    
    async def close(self):
        """Close all services"""
        await self.embedding_service.close()
        logger.info("RAG pipeline service closed")


class RAGPipelineFactory:
    """Factory for creating RAG pipeline services"""
    
    @staticmethod
    def create_pipeline(
        provider: str,
        config: Dict[str, Any],
        enable_reranking: bool = True
    ) -> RAGPipelineService:
        """
        Create RAG pipeline with specified embedding provider
        
        Args:
            provider: Embedding provider name
            config: Embedding configuration
            enable_reranking: Whether to enable reranking
            
        Returns:
            RAGPipelineService instance
        """
        # Create embedding service
        embedding_service = EmbeddingFactory.create_service(provider, config)
        
        # Create RAG pipeline
        return RAGPipelineService(
            embedding_service=embedding_service,
            enable_reranking=enable_reranking
        )
