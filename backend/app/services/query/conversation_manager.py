"""Conversation context management service"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ConversationManager:
    """Service for managing conversation context and history"""
    
    DEFAULT_HISTORY_LENGTH = 5
    MAX_HISTORY_LENGTH = 10
    SESSION_TIMEOUT_MINUTES = 30
    
    def __init__(self, history_length: int = DEFAULT_HISTORY_LENGTH):
        """
        Initialize conversation manager
        
        Args:
            history_length: Number of exchanges to keep in context
        """
        self.history_length = min(max(history_length, 1), self.MAX_HISTORY_LENGTH)
        self.conversations: Dict[str, Dict[str, Any]] = {}
        
        logger.info(f"Conversation manager initialized with history length: {self.history_length}")
    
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
        import uuid
        conversation_id = str(uuid.uuid4())
        
        self.conversations[conversation_id] = {
            'conversation_id': conversation_id,
            'user_id': user_id,
            'created_at': datetime.utcnow(),
            'last_activity': datetime.utcnow(),
            'exchanges': [],
            'metadata': {
                'total_exchanges': 0,
                'total_tokens': 0
            }
        }
        
        if initial_query:
            await self.add_exchange(conversation_id, 'user', initial_query)
        
        logger.info(f"Created conversation {conversation_id} for user {user_id}")
        return conversation_id
    
    async def add_exchange(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add an exchange to conversation
        
        Args:
            conversation_id: Conversation ID
            role: Role ('user' or 'assistant')
            content: Message content
            metadata: Optional metadata
            
        Returns:
            Exchange dictionary
        """
        if conversation_id not in self.conversations:
            raise ValueError(f"Conversation {conversation_id} not found")
        
        conversation = self.conversations[conversation_id]
        
        # Create exchange
        exchange = {
            'exchange_id': f"{conversation_id}_{len(conversation['exchanges']) + 1}",
            'role': role,
            'content': content,
            'timestamp': datetime.utcnow(),
            'metadata': metadata or {}
        }
        
        # Add to conversation
        conversation['exchanges'].append(exchange)
        
        # Trim to history length
        if len(conversation['exchanges']) > self.history_length * 2:
            # Keep last N exchanges (user + assistant pairs)
            conversation['exchanges'] = conversation['exchanges'][-(self.history_length * 2):]
        
        # Update metadata
        conversation['last_activity'] = datetime.utcnow()
        conversation['metadata']['total_exchanges'] = len(conversation['exchanges'])
        
        logger.debug(f"Added exchange to conversation {conversation_id}")
        return exchange
    
    async def get_conversation_context(
        self,
        conversation_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get conversation context for LLM
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            List of exchanges formatted for LLM
        """
        if conversation_id not in self.conversations:
            return []
        
        conversation = self.conversations[conversation_id]
        
        # Format exchanges for LLM
        context = []
        for exchange in conversation['exchanges']:
            context.append({
                'role': exchange['role'],
                'content': exchange['content']
            })
        
        return context
    
    async def get_conversation_history(
        self,
        conversation_id: str,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history
        
        Args:
            conversation_id: Conversation ID
            limit: Optional limit on number of exchanges
            
        Returns:
            List of exchanges
        """
        if conversation_id not in self.conversations:
            return []
        
        conversation = self.conversations[conversation_id]
        exchanges = conversation['exchanges']
        
        if limit:
            exchanges = exchanges[-limit:]
        
        return exchanges
    
    async def reset_conversation(
        self,
        conversation_id: str
    ) -> bool:
        """
        Reset conversation (clear history)
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if successful
        """
        if conversation_id not in self.conversations:
            return False
        
        conversation = self.conversations[conversation_id]
        conversation['exchanges'] = []
        conversation['last_activity'] = datetime.utcnow()
        conversation['metadata']['total_exchanges'] = 0
        conversation['metadata']['total_tokens'] = 0
        
        logger.info(f"Reset conversation {conversation_id}")
        return True
    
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
        if conversation_id not in self.conversations:
            return False
        
        del self.conversations[conversation_id]
        logger.info(f"Deleted conversation {conversation_id}")
        return True
    
    async def get_user_conversations(
        self,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all conversations for a user
        
        Args:
            user_id: User ID
            
        Returns:
            List of conversation summaries
        """
        conversations = []
        
        for conv_id, conv in self.conversations.items():
            if conv['user_id'] == user_id:
                conversations.append({
                    'conversation_id': conv_id,
                    'created_at': conv['created_at'].isoformat(),
                    'last_activity': conv['last_activity'].isoformat(),
                    'total_exchanges': len(conv['exchanges']),
                    'metadata': conv['metadata']
                })
        
        # Sort by last activity (most recent first)
        conversations.sort(key=lambda x: x['last_activity'], reverse=True)
        
        return conversations
    
    async def cleanup_expired_conversations(self) -> int:
        """
        Clean up expired conversations
        
        Returns:
            Number of conversations cleaned up
        """
        now = datetime.utcnow()
        timeout = timedelta(minutes=self.SESSION_TIMEOUT_MINUTES)
        
        expired_ids = []
        
        for conv_id, conv in self.conversations.items():
            if now - conv['last_activity'] > timeout:
                expired_ids.append(conv_id)
        
        for conv_id in expired_ids:
            del self.conversations[conv_id]
        
        if expired_ids:
            logger.info(f"Cleaned up {len(expired_ids)} expired conversations")
        
        return len(expired_ids)
    
    async def get_conversation_summary(
        self,
        conversation_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get conversation summary
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            Conversation summary or None
        """
        if conversation_id not in self.conversations:
            return None
        
        conversation = self.conversations[conversation_id]
        
        # Extract topics from user queries
        user_queries = [
            e['content'] for e in conversation['exchanges']
            if e['role'] == 'user'
        ]
        
        return {
            'conversation_id': conversation_id,
            'user_id': conversation['user_id'],
            'created_at': conversation['created_at'].isoformat(),
            'last_activity': conversation['last_activity'].isoformat(),
            'total_exchanges': len(conversation['exchanges']),
            'user_queries': user_queries,
            'metadata': conversation['metadata']
        }
    
    async def update_conversation_metadata(
        self,
        conversation_id: str,
        metadata: Dict[str, Any]
    ) -> bool:
        """
        Update conversation metadata
        
        Args:
            conversation_id: Conversation ID
            metadata: Metadata to update
            
        Returns:
            True if successful
        """
        if conversation_id not in self.conversations:
            return False
        
        conversation = self.conversations[conversation_id]
        conversation['metadata'].update(metadata)
        conversation['last_activity'] = datetime.utcnow()
        
        return True
    
    async def is_conversation_active(
        self,
        conversation_id: str
    ) -> bool:
        """
        Check if conversation is active (not expired)
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            True if active
        """
        if conversation_id not in self.conversations:
            return False
        
        conversation = self.conversations[conversation_id]
        now = datetime.utcnow()
        timeout = timedelta(minutes=self.SESSION_TIMEOUT_MINUTES)
        
        return (now - conversation['last_activity']) <= timeout
    
    async def get_conversation_stats(self) -> Dict[str, Any]:
        """
        Get overall conversation statistics
        
        Returns:
            Statistics dictionary
        """
        total_conversations = len(self.conversations)
        total_exchanges = sum(
            len(conv['exchanges'])
            for conv in self.conversations.values()
        )
        
        # Count active conversations
        active_count = 0
        now = datetime.utcnow()
        timeout = timedelta(minutes=self.SESSION_TIMEOUT_MINUTES)
        
        for conv in self.conversations.values():
            if (now - conv['last_activity']) <= timeout:
                active_count += 1
        
        return {
            'total_conversations': total_conversations,
            'active_conversations': active_count,
            'total_exchanges': total_exchanges,
            'average_exchanges_per_conversation': (
                total_exchanges / total_conversations
                if total_conversations > 0 else 0
            )
        }
