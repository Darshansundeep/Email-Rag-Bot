"""Email chunking service"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import re

logger = logging.getLogger(__name__)


@dataclass
class EmailChunk:
    """Represents a chunk of email text with metadata"""
    text: str
    chunk_index: int
    email_id: str
    user_id: str
    sender: str
    sender_email: str
    date: str
    folder: str
    has_attachments: bool
    subject: str
    token_count: Optional[int] = None


class EmailChunker:
    """Service for chunking email text for embedding"""
    
    def __init__(
        self,
        short_email_chunk_size: int = 300,
        long_email_chunk_size: int = 700,
        chunk_overlap: int = 50,
        short_email_threshold: int = 1000  # tokens
    ):
        """
        Initialize email chunker
        
        Args:
            short_email_chunk_size: Chunk size for short emails (in tokens)
            long_email_chunk_size: Chunk size for long emails (in tokens)
            chunk_overlap: Overlap between chunks (in tokens)
            short_email_threshold: Token count threshold for short vs long emails
        """
        self.short_email_chunk_size = short_email_chunk_size
        self.long_email_chunk_size = long_email_chunk_size
        self.chunk_overlap = chunk_overlap
        self.short_email_threshold = short_email_threshold
    
    async def chunk_email(
        self,
        email_data: Dict[str, Any],
        text: str
    ) -> List[EmailChunk]:
        """
        Chunk email text based on email length
        
        Args:
            email_data: Email metadata (id, user_id, sender, etc.)
            text: Full email text to chunk
            
        Returns:
            List of EmailChunk objects
        """
        try:
            # Estimate token count (rough approximation: ~0.75 words per token)
            estimated_tokens = self._estimate_token_count(text)
            
            # Determine chunk size based on email length
            if estimated_tokens < self.short_email_threshold:
                chunk_size = self.short_email_chunk_size
                logger.debug(f"Short email ({estimated_tokens} tokens), using chunk size {chunk_size}")
            else:
                chunk_size = self.long_email_chunk_size
                logger.debug(f"Long email ({estimated_tokens} tokens), using chunk size {chunk_size}")
            
            # Split text into chunks
            chunks = await self._split_text_into_chunks(
                text,
                chunk_size,
                self.chunk_overlap
            )
            
            # Create EmailChunk objects with metadata
            email_chunks = []
            for i, chunk_text in enumerate(chunks):
                chunk = EmailChunk(
                    text=chunk_text,
                    chunk_index=i,
                    email_id=email_data.get('id', ''),
                    user_id=email_data.get('user_id', ''),
                    sender=email_data.get('sender', ''),
                    sender_email=email_data.get('sender_email', ''),
                    date=email_data.get('received_date', '') or email_data.get('date', ''),
                    folder=email_data.get('folder', 'inbox'),
                    has_attachments=email_data.get('has_attachments', False),
                    subject=email_data.get('subject', ''),
                    token_count=self._estimate_token_count(chunk_text)
                )
                email_chunks.append(chunk)
            
            logger.info(
                f"Chunked email {email_data.get('id')} into "
                f"{len(email_chunks)} chunks (total tokens: {estimated_tokens})"
            )
            
            return email_chunks
        
        except Exception as e:
            logger.error(f"Error chunking email: {e}")
            raise
    
    async def _split_text_into_chunks(
        self,
        text: str,
        chunk_size: int,
        overlap: int
    ) -> List[str]:
        """
        Split text into chunks with overlap
        
        Args:
            text: Text to split
            chunk_size: Target chunk size in tokens
            overlap: Overlap between chunks in tokens
            
        Returns:
            List of text chunks
        """
        if not text:
            return []
        
        # Convert token sizes to approximate character counts
        # Average: ~4 characters per token
        chunk_size_chars = chunk_size * 4
        overlap_chars = overlap * 4
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            # Calculate end position
            end = min(start + chunk_size_chars, text_length)
            
            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence-ending punctuation
                sentence_end = text.rfind('.', start, end)
                if sentence_end > start + chunk_size_chars // 2:
                    end = sentence_end + 1
                else:
                    # Try to break at word boundary
                    space_pos = text.rfind(' ', start, end)
                    if space_pos > start + chunk_size_chars // 2:
                        end = space_pos
            
            # Extract chunk
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - overlap_chars
            
            # Ensure we make progress
            if start <= end - chunk_size_chars:
                start = end
        
        return chunks
    
    def _estimate_token_count(self, text: str) -> int:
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
    
    async def chunk_multiple_emails(
        self,
        emails: List[Dict[str, Any]]
    ) -> List[EmailChunk]:
        """
        Chunk multiple emails
        
        Args:
            emails: List of email data dictionaries
            
        Returns:
            List of all EmailChunk objects
        """
        all_chunks = []
        
        for email_data in emails:
            try:
                # Extract text from email
                text = email_data.get('full_text', '')
                if not text:
                    # Try to build text from parts
                    text = self._build_email_text(email_data)
                
                if text:
                    chunks = await self.chunk_email(email_data, text)
                    all_chunks.extend(chunks)
            
            except Exception as e:
                logger.error(f"Error chunking email {email_data.get('id')}: {e}")
                continue
        
        logger.info(f"Chunked {len(emails)} emails into {len(all_chunks)} total chunks")
        return all_chunks
    
    def _build_email_text(self, email_data: Dict[str, Any]) -> str:
        """
        Build email text from email data dictionary
        
        Args:
            email_data: Email data dictionary
            
        Returns:
            Combined email text
        """
        parts = []
        
        # Add subject
        if email_data.get('subject'):
            parts.append(f"Subject: {email_data['subject']}")
        
        # Add sender
        if email_data.get('sender_email'):
            parts.append(f"From: {email_data['sender_email']}")
        
        # Add recipients
        recipients = email_data.get('recipients', [])
        if recipients:
            if isinstance(recipients, list):
                parts.append(f"To: {', '.join(recipients)}")
            else:
                parts.append(f"To: {recipients}")
        
        # Add body
        body = email_data.get('body', '') or email_data.get('body_text', '')
        if body:
            parts.append(f"\nBody:\n{body}")
        
        return '\n'.join(parts)
    
    def get_chunk_metadata(self, chunk: EmailChunk) -> Dict[str, Any]:
        """
        Convert EmailChunk to metadata dictionary for ChromaDB
        
        Args:
            chunk: EmailChunk object
            
        Returns:
            Metadata dictionary
        """
        return {
            'email_id': chunk.email_id,
            'chunk_index': chunk.chunk_index,
            'user_id': chunk.user_id,
            'sender': chunk.sender,
            'sender_email': chunk.sender_email,
            'date': chunk.date,
            'folder': chunk.folder,
            'has_attachments': chunk.has_attachments,
            'subject': chunk.subject,
            'token_count': chunk.token_count or 0
        }
    
    async def optimize_chunk_for_context(
        self,
        chunk: EmailChunk,
        max_tokens: int = 500
    ) -> str:
        """
        Optimize chunk for context window
        
        Args:
            chunk: EmailChunk object
            max_tokens: Maximum tokens for context
            
        Returns:
            Optimized chunk text
        """
        text = chunk.text
        
        # If chunk is already small enough, return as-is
        if self._estimate_token_count(text) <= max_tokens:
            return text
        
        # Truncate to max_tokens
        target_chars = max_tokens * 4
        truncated = text[:target_chars]
        
        # Try to break at sentence boundary
        last_period = truncated.rfind('.')
        if last_period > target_chars // 2:
            truncated = truncated[:last_period + 1]
        else:
            # Break at word boundary
            last_space = truncated.rfind(' ')
            if last_space > target_chars // 2:
                truncated = truncated[:last_space]
        
        return truncated.strip()
