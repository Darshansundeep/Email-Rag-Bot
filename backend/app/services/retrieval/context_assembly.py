"""Context assembly service for RAG"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ContextChunk:
    """Represents a chunk of context with metadata"""
    text: str
    email_id: str
    chunk_index: int
    sender: str
    sender_email: str
    date: str
    subject: str
    similarity_score: float
    token_count: int


class ContextAssemblyService:
    """Service for assembling context from retrieved email chunks"""
    
    DEFAULT_TOP_K = 10
    DEFAULT_MAX_TOKENS = 4000
    DEFAULT_HISTORY_EXCHANGES = 5
    
    def __init__(
        self,
        top_k: int = DEFAULT_TOP_K,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        history_exchanges: int = DEFAULT_HISTORY_EXCHANGES
    ):
        """
        Initialize context assembly service
        
        Args:
            top_k: Number of top chunks to include
            max_tokens: Maximum tokens in context window
            history_exchanges: Number of conversation history exchanges to include
        """
        self.top_k = top_k
        self.max_tokens = max_tokens
        self.history_exchanges = history_exchanges
        
        logger.info(
            f"Context assembly service initialized: "
            f"top_k={top_k}, max_tokens={max_tokens}"
        )
    
    async def assemble_context(
        self,
        search_results: Dict[str, Any],
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Assemble context from search results and conversation history
        
        Args:
            search_results: Vector search results from ChromaDB
            conversation_history: Optional conversation history
            
        Returns:
            Assembled context with metadata
        """
        try:
            # Parse search results into ContextChunk objects
            chunks = self._parse_search_results(search_results)
            
            # Select top-K chunks
            top_chunks = chunks[:self.top_k]
            
            # Add conversation history
            context_text = self._build_context_text(
                top_chunks,
                conversation_history
            )
            
            # Estimate token count
            token_count = self._estimate_tokens(context_text)
            
            # Optimize if over token limit
            if token_count > self.max_tokens:
                context_text, top_chunks = await self._optimize_context(
                    top_chunks,
                    conversation_history
                )
                token_count = self._estimate_tokens(context_text)
            
            # Build context metadata
            context_metadata = {
                'chunk_count': len(top_chunks),
                'token_count': token_count,
                'email_ids': list(set(chunk.email_id for chunk in top_chunks)),
                'includes_history': conversation_history is not None
            }
            
            logger.info(
                f"Assembled context: {len(top_chunks)} chunks, "
                f"{token_count} tokens, {len(context_metadata['email_ids'])} emails"
            )
            
            return {
                'context_text': context_text,
                'chunks': top_chunks,
                'metadata': context_metadata
            }
        
        except Exception as e:
            logger.error(f"Error assembling context: {e}")
            raise
    
    def _parse_search_results(
        self,
        search_results: Dict[str, Any]
    ) -> List[ContextChunk]:
        """
        Parse ChromaDB search results into ContextChunk objects
        
        Args:
            search_results: ChromaDB search results
            
        Returns:
            List of ContextChunk objects
        """
        chunks = []
        
        if not search_results:
            return chunks
        
        ids = search_results.get('ids', [[]])[0] if search_results.get('ids') else []
        documents = search_results.get('documents', [[]])[0] if search_results.get('documents') else []
        metadatas = search_results.get('metadatas', [[]])[0] if search_results.get('metadatas') else []
        distances = search_results.get('distances', [[]])[0] if search_results.get('distances') else []
        
        for i, (chunk_id, doc, meta, dist) in enumerate(zip(ids, documents, metadatas, distances)):
            # Convert distance to similarity score (cosine)
            similarity = 1.0 - dist
            
            chunk = ContextChunk(
                text=doc,
                email_id=meta.get('email_id', ''),
                chunk_index=meta.get('chunk_index', i),
                sender=meta.get('sender', ''),
                sender_email=meta.get('sender_email', ''),
                date=meta.get('date', ''),
                subject=meta.get('subject', ''),
                similarity_score=similarity,
                token_count=meta.get('token_count', 0)
            )
            chunks.append(chunk)
        
        # Sort by similarity score (descending)
        chunks.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return chunks
    
    def _build_context_text(
        self,
        chunks: List[ContextChunk],
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        Build context text from chunks and conversation history
        
        Args:
            chunks: Context chunks
            conversation_history: Optional conversation history
            
        Returns:
            Formatted context text
        """
        parts = []
        
        # Add conversation history if available
        if conversation_history:
            parts.append(self._format_conversation_history(conversation_history))
            parts.append("\n" + "="*80 + "\n")
        
        # Add email chunks
        parts.append("RELEVANT EMAIL CONTENT:\n")
        
        for i, chunk in enumerate(chunks, 1):
            parts.append(f"\n--- Email Chunk {i} ---")
            parts.append(f"From: {chunk.sender_email}")
            parts.append(f"Date: {chunk.date}")
            parts.append(f"Subject: {chunk.subject}")
            parts.append(f"Similarity: {chunk.similarity_score:.3f}")
            parts.append(f"\n{chunk.text}")
            parts.append("\n" + "-"*80)
        
        return '\n'.join(parts)
    
    def _format_conversation_history(
        self,
        history: List[Dict[str, Any]]
    ) -> str:
        """
        Format conversation history for context
        
        Args:
            history: List of conversation exchanges
            
        Returns:
            Formatted history text
        """
        if not history:
            return ""
        
        # Take last N exchanges
        recent_history = history[-self.history_exchanges:]
        
        parts = ["CONVERSATION HISTORY:\n"]
        
        for i, exchange in enumerate(recent_history, 1):
            parts.append(f"\n--- Exchange {i} ---")
            
            # User query
            if 'query' in exchange:
                parts.append(f"User: {exchange['query']}")
            
            # Assistant response
            if 'response' in exchange:
                parts.append(f"Assistant: {exchange['response']}")
            
            # Email references
            if 'email_ids' in exchange and exchange['email_ids']:
                parts.append(f"Referenced emails: {', '.join(exchange['email_ids'])}")
        
        return '\n'.join(parts)
    
    async def _optimize_context(
        self,
        chunks: List[ContextChunk],
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> tuple:
        """
        Optimize context to fit within token limit
        
        Args:
            chunks: Context chunks
            conversation_history: Optional conversation history
            
        Returns:
            Tuple of (optimized_text, optimized_chunks)
        """
        # Remove conversation history first (less important than current results)
        optimized_chunks = chunks.copy()
        
        # Remove chunks one by one until under token limit
        while self._estimate_context_tokens(optimized_chunks) > self.max_tokens:
            if not optimized_chunks:
                break
            
            # Remove the least relevant chunk (last in sorted list)
            optimized_chunks.pop()
        
        # Rebuild context text
        context_text = self._build_context_text(
            optimized_chunks,
            None  # Exclude history to save tokens
        )
        
        logger.warning(
            f"Context optimized: removed {len(chunks) - len(optimized_chunks)} chunks "
            f"to fit within {self.max_tokens} tokens"
        )
        
        return context_text, optimized_chunks
    
    def _estimate_context_tokens(self, chunks: List[ContextChunk]) -> int:
        """
        Estimate total tokens for context (excluding history)
        
        Args:
            chunks: Context chunks
            
        Returns:
            Estimated token count
        """
        # Base overhead for formatting
        base_tokens = 100
        
        # Sum chunk tokens
        chunk_tokens = sum(chunk.token_count for chunk in chunks)
        
        return base_tokens + chunk_tokens
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count from text
        
        Args:
            text: Text to estimate
            
        Returns:
            Estimated token count
        """
        if not text:
            return 0
        
        # Rough approximation: ~0.75 words per token
        words = len(text.split())
        tokens = int(words / 0.75)
        
        return max(tokens, 1)
    
    def get_context_summary(self, context: Dict[str, Any]) -> str:
        """
        Get a summary of the assembled context
        
        Args:
            context: Assembled context dictionary
            
        Returns:
            Context summary string
        """
        metadata = context.get('metadata', {})
        
        summary = (
            f"Context assembled from {metadata.get('chunk_count', 0)} chunks "
            f"({metadata.get('token_count', 0)} tokens) "
            f"from {len(metadata.get('email_ids', []))} emails"
        )
        
        if metadata.get('includes_history'):
            summary += " (includes conversation history)"
        
        return summary
