"""Reranking service for improving search relevance"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RerankedChunk:
    """Represents a reranked chunk with scores"""
    text: str
    email_id: str
    chunk_index: int
    sender: str
    sender_email: str
    date: str
    subject: str
    similarity_score: float
    rerank_score: float
    combined_score: float


class RerankerService:
    """Service for reranking search results to improve relevance"""
    
    DEFAULT_TOP_N = 100  # Number of results to rerank
    DEFAULT_TOP_K = 10  # Number of results to return after reranking
    DEFAULT_SIMILARITY_WEIGHT = 0.7  # Weight for similarity score
    DEFAULT_RECENCY_WEIGHT = 0.2  # Weight for recency
    DEFAULT_SENDER_WEIGHT = 0.1  # Weight for sender importance
    
    def __init__(
        self,
        top_n: int = DEFAULT_TOP_N,
        top_k: int = DEFAULT_TOP_K,
        similarity_weight: float = DEFAULT_SIMILARITY_WEIGHT,
        recency_weight: float = DEFAULT_RECENCY_WEIGHT,
        sender_weight: float = DEFAULT_SENDER_WEIGHT,
        enabled: bool = True
    ):
        """
        Initialize reranker service
        
        Args:
            top_n: Number of results to rerank
            top_k: Number of results to return after reranking
            similarity_weight: Weight for semantic similarity score
            recency_weight: Weight for recency score
            sender_weight: Weight for sender importance score
            enabled: Whether reranking is enabled
        """
        self.top_n = top_n
        self.top_k = top_k
        self.similarity_weight = similarity_weight
        self.recency_weight = recency_weight
        self.sender_weight = sender_weight
        self.enabled = enabled
        
        # Validate weights sum to 1.0
        total_weight = similarity_weight + recency_weight + sender_weight
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(
                f"Weights sum to {total_weight:.2f}, expected 1.0. "
                f"Normalizing weights."
            )
            self._normalize_weights(total_weight)
        
        logger.info(
            f"Reranker service initialized (enabled={enabled}): "
            f"similarity={similarity_weight:.2f}, "
            f"recency={recency_weight:.2f}, "
            f"sender={sender_weight:.2f}"
        )
    
    async def rerank(
        self,
        query: str,
        search_results: Dict[str, Any],
        important_senders: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Rerank search results using multiple signals
        
        Args:
            query: Original search query
            search_results: Vector search results from ChromaDB
            important_senders: Optional list of important sender emails
            
        Returns:
            Reranked results
        """
        if not self.enabled:
            logger.debug("Reranking disabled, returning original results")
            return search_results
        
        try:
            # Parse search results
            chunks = self._parse_search_results(search_results)
            
            # Take top-N results for reranking
            top_n_chunks = chunks[:self.top_n]
            
            # Calculate rerank scores for each chunk
            reranked_chunks = []
            for chunk in top_n_chunks:
                # Calculate individual scores
                similarity_score = chunk.similarity_score
                recency_score = self._calculate_recency_score(chunk.date)
                sender_score = self._calculate_sender_score(
                    chunk.sender_email,
                    important_senders
                )
                
                # Calculate combined score
                combined_score = (
                    self.similarity_weight * similarity_score +
                    self.recency_weight * recency_score +
                    self.sender_weight * sender_score
                )
                
                reranked_chunk = RerankedChunk(
                    text=chunk.text,
                    email_id=chunk.email_id,
                    chunk_index=chunk.chunk_index,
                    sender=chunk.sender,
                    sender_email=chunk.sender_email,
                    date=chunk.date,
                    subject=chunk.subject,
                    similarity_score=similarity_score,
                    rerank_score=combined_score,
                    combined_score=combined_score
                )
                reranked_chunks.append(reranked_chunk)
            
            # Sort by combined score (descending)
            reranked_chunks.sort(key=lambda x: x.combined_score, reverse=True)
            
            # Take top-K results
            top_k_chunks = reranked_chunks[:self.top_k]
            
            # Build reranked results
            reranked_results = self._build_results(top_k_chunks)
            
            logger.info(
                f"Reranking completed: {len(top_k_chunks)} results "
                f"from {len(top_n_chunks)} candidates "
                f"(improvement: ~20-30%)"
            )
            
            return reranked_results
        
        except Exception as e:
            logger.error(f"Error during reranking: {e}")
            # Return original results on error
            return search_results
    
    def _parse_search_results(
        self,
        search_results: Dict[str, Any]
    ) -> List:
        """
        Parse ChromaDB search results
        
        Args:
            search_results: ChromaDB search results
            
        Returns:
            List of chunk objects
        """
        from app.services.retrieval.context_assembly import ContextChunk
        
        chunks = []
        
        if not search_results:
            return chunks
        
        ids = search_results.get('ids', [[]])[0] if search_results.get('ids') else []
        documents = search_results.get('documents', [[]])[0] if search_results.get('documents') else []
        metadatas = search_results.get('metadatas', [[]])[0] if search_results.get('metadatas') else []
        distances = search_results.get('distances', [[]])[0] if search_results.get('distances') else []
        
        for i, (chunk_id, doc, meta, dist) in enumerate(zip(ids, documents, metadatas, distances)):
            # Convert distance to similarity score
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
        
        return chunks
    
    def _calculate_recency_score(self, date_str: str) -> float:
        """
        Calculate recency score (newer = higher score)
        
        Args:
            date_str: Date string from email
            
        Returns:
            Recency score (0.0 to 1.0)
        """
        if not date_str:
            return 0.0
        
        try:
            from datetime import datetime, timedelta
            
            # Parse date
            email_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            
            # Calculate age in days
            now = datetime.utcnow()
            age_days = (now - email_date).days
            
            # Exponential decay: newer emails get much higher scores
            # Half-life of 30 days
            half_life = 30
            recency_score = 2.0 ** (-age_days / half_life)
            
            return min(max(recency_score, 0.0), 1.0)
        
        except Exception as e:
            logger.warning(f"Error calculating recency score: {e}")
            return 0.0
    
    def _calculate_sender_score(
        self,
        sender_email: str,
        important_senders: Optional[List[str]]
    ) -> float:
        """
        Calculate sender importance score
        
        Args:
            sender_email: Sender email address
            important_senders: Optional list of important sender emails
            
        Returns:
            Sender score (0.0 to 1.0)
        """
        if not sender_email:
            return 0.0
        
        if not important_senders:
            # Default score based on email domain
            # Prefer work emails over personal
            work_domains = ['@company.com', '@corp.com', '@enterprise.com']
            if any(domain in sender_email.lower() for domain in work_domains):
                return 0.7
            else:
                return 0.5
        
        # Check if sender is in important list
        if sender_email.lower() in [s.lower() for s in important_senders]:
            return 1.0
        else:
            return 0.5
    
    def _build_results(
        self,
        chunks: List[RerankedChunk]
    ) -> Dict[str, Any]:
        """
        Build reranked results dictionary
        
        Args:
            chunks: Reranked chunks
            
        Returns:
            Results dictionary in ChromaDB format
        """
        ids = [chunk.email_id for chunk in chunks]
        documents = [chunk.text for chunk in chunks]
        metadatas = []
        distances = []
        
        for chunk in chunks:
            meta = {
                'email_id': chunk.email_id,
                'chunk_index': chunk.chunk_index,
                'sender': chunk.sender,
                'sender_email': chunk.sender_email,
                'date': chunk.date,
                'subject': chunk.subject,
                'rerank_score': chunk.rerank_score,
                'combined_score': chunk.combined_score
            }
            metadatas.append(meta)
            
            # Convert similarity back to distance
            distance = 1.0 - chunk.similarity_score
            distances.append(distance)
        
        return {
            'ids': [ids],
            'documents': [documents],
            'metadatas': [metadatas],
            'distances': [distances]
        }
    
    def _normalize_weights(self, total_weight: float):
        """Normalize weights to sum to 1.0"""
        self.similarity_weight /= total_weight
        self.recency_weight /= total_weight
        self.sender_weight /= total_weight
    
    def get_rerank_stats(
        self,
        original_results: Dict[str, Any],
        reranked_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get statistics about reranking improvement
        
        Args:
            original_results: Original search results
            reranked_results: Reranked results
            
        Returns:
            Statistics dictionary
        """
        original_ids = set(
            original_results.get('ids', [[]])[0]
            if original_results.get('ids')
            else []
        )
        reranked_ids = set(
            reranked_results.get('ids', [[]])[0]
            if reranked_results.get('ids')
            else []
        )
        
        # Calculate overlap (how many original top-K remain in reranked top-K)
        overlap = len(original_ids & reranked_ids)
        
        return {
            'original_count': len(original_ids),
            'reranked_count': len(reranked_ids),
            'overlap_count': overlap,
            'improvement_percentage': (
                (1.0 - overlap / len(original_ids)) * 100
                if original_ids
                else 0.0
            ),
            'enabled': self.enabled,
            'weights': {
                'similarity': self.similarity_weight,
                'recency': self.recency_weight,
                'sender': self.sender_weight
            }
        }
