"""Main query service orchestrating query processing"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from datetime import datetime
import hashlib
import json

from app.services.query.query_understanding import QueryUnderstandingService
from app.services.query.response_generation import ResponseGenerationService
from app.services.query.conversation_manager import ConversationManager
from app.services.query.query_analytics import QueryAnalytics
from app.services.rag_pipeline import RAGPipelineService
from app.core.redis_client import RedisCache

logger = logging.getLogger(__name__)


class QueryService:
    """Main service for processing user queries"""
    
    CACHE_TTL_SECONDS = 3600  # 1 hour
    QUERY_TIMEOUT_SECONDS = 30
    DEFAULT_TOP_K = 10
    
    def __init__(
        self,
        llm_service: Any,
        rag_pipeline: RAGPipelineService,
        conversation_manager: Optional[ConversationManager] = None,
        analytics: Optional[QueryAnalytics] = None
    ):
        """
        Initialize query service
        
        Args:
            llm_service: LLM service instance
            rag_pipeline: RAG pipeline service
            conversation_manager: Optional conversation manager
            analytics: Optional analytics service
        """
        self.llm_service = llm_service
        self.rag_pipeline = rag_pipeline
        
        # Initialize components
        self.query_understanding = QueryUnderstandingService()
        self.response_generator = ResponseGenerationService(llm_service)
        self.conversation_manager = conversation_manager or ConversationManager()
        self.analytics = analytics or QueryAnalytics()
        
        logger.info("Query service initialized")
    
    async def process_query(
        self,
        user_id: str,
        query: str,
        conversation_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = DEFAULT_TOP_K,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Process a user query
        
        Args:
            user_id: User ID
            query: User query text
            conversation_id: Optional conversation ID
            filters: Optional metadata filters
            top_k: Number of results to retrieve
            stream: Whether to stream response
            
        Returns:
            Query response with answer, context, and metadata
        """
        start_time = datetime.utcnow()
        query_id = self._generate_query_id(query, user_id)
        
        try:
            # Step 1: Check cache
            cache_key = self._get_cache_key(user_id, query, filters)
            cached_response = await RedisCache.get(cache_key)
            
            if cached_response:
                logger.info(f"Cache hit for query {query_id}")
                return json.loads(cached_response)
            
            # Step 2: Understand query
            query_analysis = await self.query_understanding.analyze_query(query)
            
            # Step 3: Get conversation context
            conversation_context = []
            if conversation_id:
                conversation_context = await self.conversation_manager.get_conversation_context(conversation_id)
            
            # Step 4: Retrieve relevant emails
            retrieval_result = await self.rag_pipeline.retrieve_relevant_emails(
                query=query,
                user_id=user_id,
                filters=filters,
                top_k=top_k,
                conversation_history=conversation_context
            )
            
            # Step 5: Determine response type
            response_type = self._determine_response_type(query_analysis['query_type'])
            
            # Step 6: Generate response
            response = await self.response_generator.generate_response(
                query=query,
                context=retrieval_result,
                response_type=response_type,
                stream=stream
            )
            
            # Step 7: Calculate processing time
            processing_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            # Step 8: Build final response
            final_response = {
                'query_id': query_id,
                'query': query,
                'answer': response.get('content', ''),
                'response_type': response_type,
                'emails': retrieval_result.get('emails', []),
                'total_found': len(retrieval_result.get('emails', [])),
                'citations': response.get('citations', []),
                'confidence': response.get('confidence', 0.0),
                'conversation_id': conversation_id,
                'query_analysis': query_analysis,
                'metadata': {
                    'processing_time_ms': processing_time_ms,
                    'tokens_used': response.get('metadata', {}).get('total_tokens', 0),
                    'cost': response.get('metadata', {}).get('cost', 0.0),
                    'model': response.get('metadata', {}).get('model', ''),
                    'emails_retrieved': len(retrieval_result.get('emails', [])),
                    'chunks_used': len(retrieval_result.get('chunks', [])),
                    'reranking_enabled': retrieval_result.get('reranking_enabled', False),
                    'generated_at': datetime.utcnow().isoformat()
                }
            }
            
            # Step 9: Update conversation
            if conversation_id:
                await self.conversation_manager.add_exchange(
                    conversation_id=conversation_id,
                    role='user',
                    content=query,
                    metadata={'query_id': query_id, 'query_analysis': query_analysis}
                )
                
                await self.conversation_manager.add_exchange(
                    conversation_id=conversation_id,
                    role='assistant',
                    content=response.get('content', ''),
                    metadata={
                        'query_id': query_id,
                        'response_type': response_type,
                        'citations': response.get('citations', [])
                    }
                )
            
            # Step 10: Cache response
            await RedisCache.set(
                cache_key,
                json.dumps(final_response),
                self.CACHE_TTL_SECONDS
            )
            
            # Step 11: Track analytics
            await self.analytics.track_query(
                query_id=query_id,
                user_id=user_id,
                query_text=query,
                query_type=query_analysis['query_type'],
                processing_time_ms=processing_time_ms,
                tokens_used=response.get('metadata', {}).get('total_tokens', 0),
                cost=response.get('metadata', {}).get('cost', 0.0),
                result_count=len(retrieval_result.get('emails', [])),
                success=True
            )
            
            logger.info(f"Processed query {query_id} successfully")
            return final_response
        
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            
            # Track failed query
            processing_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            await self.analytics.track_query(
                query_id=query_id,
                user_id=user_id,
                query_text=query,
                query_type='search',
                processing_time_ms=processing_time_ms,
                tokens_used=0,
                cost=0.0,
                result_count=0,
                success=False,
                error=str(e)
            )
            
            raise
    
    async def process_streaming_query(
        self,
        user_id: str,
        query: str,
        conversation_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = DEFAULT_TOP_K
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process a query with streaming response
        
        Args:
            user_id: User ID
            query: User query text
            conversation_id: Optional conversation ID
            filters: Optional metadata filters
            top_k: Number of results to retrieve
            
        Yields:
            Response chunks
        """
        start_time = datetime.utcnow()
        query_id = self._generate_query_id(query, user_id)
        
        try:
            # Understand query
            query_analysis = await self.query_understanding.analyze_query(query)
            
            # Get conversation context
            conversation_context = []
            if conversation_id:
                conversation_context = await self.conversation_manager.get_conversation_context(conversation_id)
            
            # Retrieve relevant emails
            retrieval_result = await self.rag_pipeline.retrieve_relevant_emails(
                query=query,
                user_id=user_id,
                filters=filters,
                top_k=top_k,
                conversation_history=conversation_context
            )
            
            # Determine response type
            response_type = self._determine_response_type(query_analysis['query_type'])
            
            # Generate streaming response
            response = await self.response_generator.generate_response(
                query=query,
                context=retrieval_result,
                response_type=response_type,
                stream=True
            )
            
            # Yield metadata first
            yield {
                'type': 'metadata',
                'query_id': query_id,
                'query': query,
                'emails': retrieval_result.get('emails', []),
                'total_found': len(retrieval_result.get('emails', [])),
                'query_analysis': query_analysis
            }
            
            # Stream content
            full_content = ''
            async for chunk in response.get('stream', []):
                full_content += chunk
                yield {
                    'type': 'chunk',
                    'content': chunk
                }
            
            # Calculate processing time
            processing_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            # Yield final metadata
            yield {
                'type': 'complete',
                'query_id': query_id,
                'processing_time_ms': processing_time_ms,
                'generated_at': datetime.utcnow().isoformat()
            }
            
            # Update conversation
            if conversation_id:
                await self.conversation_manager.add_exchange(
                    conversation_id=conversation_id,
                    role='user',
                    content=query,
                    metadata={'query_id': query_id}
                )
                
                await self.conversation_manager.add_exchange(
                    conversation_id=conversation_id,
                    role='assistant',
                    content=full_content,
                    metadata={'query_id': query_id, 'response_type': response_type}
                )
            
            # Track analytics
            await self.analytics.track_query(
                query_id=query_id,
                user_id=user_id,
                query_text=query,
                query_type=query_analysis['query_type'],
                processing_time_ms=processing_time_ms,
                tokens_used=0,  # Streaming doesn't provide token count
                cost=0.0,
                result_count=len(retrieval_result.get('emails', [])),
                success=True
            )
        
        except Exception as e:
            logger.error(f"Error processing streaming query: {e}")
            yield {
                'type': 'error',
                'error': str(e),
                'query_id': query_id
            }
    
    async def create_conversation(
        self,
        user_id: str,
        initial_query: Optional[str] = None
    ) -> str:
        """
        Create a new conversation
        
        Args:
            user_id: User ID
            initial_query: Optional initial query
            
        Returns:
            Conversation ID
        """
        return await self.conversation_manager.create_conversation(user_id, initial_query)
    
    async def get_conversation_history(
        self,
        conversation_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history
        
        Args:
            conversation_id: Conversation ID
            limit: Optional limit
            
        Returns:
            List of exchanges
        """
        return await self.conversation_manager.get_conversation_history(conversation_id, limit)
    
    async def reset_conversation(
        self,
        conversation_id: str
    ) -> bool:
        """
        Reset conversation
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if successful
        """
        return await self.conversation_manager.reset_conversation(conversation_id)
    
    async def delete_conversation(
        self,
        conversation_id: str
    ) -> bool:
        """
        Delete conversation
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if successful
        """
        return await self.conversation_manager.delete_conversation(conversation_id)
    
    async def get_user_conversations(
        self,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all conversations for a user
        
        Args:
            user_id: User ID
            
        Returns:
            List of conversations
        """
        return await self.conversation_manager.get_user_conversations(user_id)
    
    async def invalidate_cache_for_user(self, user_id: str):
        """
        Invalidate all cache entries for a user (e.g., after email sync)
        
        Args:
            user_id: User ID
        """
        # This would require pattern-based cache deletion
        # For now, we'll note that cache invalidation is needed
        logger.info(f"Cache invalidation requested for user {user_id}")
        # In production, implement pattern-based deletion or user-specific cache keys
    
    async def get_query_analytics(
        self,
        user_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get analytics for a user
        
        Args:
            user_id: User ID
            start_date: Optional start date
            end_date: Optional end date
            
        Returns:
            Analytics dictionary
        """
        return await self.analytics.get_user_analytics(user_id, start_date, end_date)
    
    async def get_system_analytics(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get system-wide analytics
        
        Args:
            start_date: Optional start date
            end_date: Optional end date
            
        Returns:
            System analytics dictionary
        """
        return await self.analytics.get_system_analytics(start_date, end_date)
    
    async def batch_process_queries(
        self,
        user_id: str,
        queries: List[str],
        conversation_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Process multiple queries in batch
        
        Args:
            user_id: User ID
            queries: List of queries
            conversation_id: Optional conversation ID
            filters: Optional filters
            
        Returns:
            List of responses
        """
        results = []
        
        for query in queries:
            try:
                result = await self.process_query(
                    user_id=user_id,
                    query=query,
                    conversation_id=conversation_id,
                    filters=filters,
                    stream=False
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Error processing batch query: {e}")
                results.append({
                    'query': query,
                    'error': str(e),
                    'success': False
                })
        
        return results
    
    def _generate_query_id(self, query: str, user_id: str) -> str:
        """
        Generate unique query ID
        
        Args:
            query: Query text
            user_id: User ID
            
        Returns:
            Query ID
        """
        timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
        hash_input = f"{user_id}:{query}:{timestamp}"
        query_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]
        return f"q_{timestamp}_{query_hash}"
    
    def _get_cache_key(
        self,
        user_id: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate cache key for query
        
        Args:
            user_id: User ID
            query: Query text
            filters: Optional filters
            
        Returns:
            Cache key
        """
        # Normalize query
        normalized_query = query.lower().strip()
        
        # Create key components
        components = [f"user:{user_id}", f"query:{normalized_query}"]
        
        if filters:
            # Sort filters for consistent key
            sorted_filters = json.dumps(filters, sort_keys=True)
            components.append(f"filters:{sorted_filters}")
        
        # Hash components
        hash_input = ":".join(components)
        cache_hash = hashlib.md5(hash_input.encode()).hexdigest()
        
        return f"query:{cache_hash}"
    
    def _determine_response_type(self, query_type: str) -> str:
        """
        Determine response type based on query type
        
        Args:
            query_type: Query type from analysis
            
        Returns:
            Response type
        """
        response_type_map = {
            'search': 'answer',
            'summary': 'summary',
            'report': 'report',
            'analysis': 'analysis',
            'comparison': 'analysis'
        }
        
        return response_type_map.get(query_type, 'answer')
    
    async def get_service_stats(self) -> Dict[str, Any]:
        """
        Get query service statistics
        
        Returns:
            Service statistics
        """
        # Get conversation stats
        conversation_stats = await self.conversation_manager.get_conversation_stats()
        
        # Get performance metrics
        performance_metrics = await self.analytics.get_performance_metrics()
        
        return {
            'conversations': conversation_stats,
            'performance': performance_metrics,
            'cache_ttl_seconds': self.CACHE_TTL_SECONDS,
            'query_timeout_seconds': self.QUERY_TIMEOUT_SECONDS,
            'default_top_k': self.DEFAULT_TOP_K
        }
    
    async def cleanup(self):
        """
        Cleanup resources
        """
        # Cleanup expired conversations
        await self.conversation_manager.cleanup_expired_conversations()
        
        # Cleanup old analytics
        await self.analytics.cleanup_old_metrics()
        
        logger.info("Query service cleanup complete")
