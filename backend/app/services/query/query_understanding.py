"""Query understanding service for analyzing user queries"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import re

logger = logging.getLogger(__name__)


class QueryUnderstandingService:
    """Service for analyzing and understanding user queries"""
    
    # Query types
    QUERY_TYPES = {
        'search': 'Find specific emails or information',
        'summary': 'Summarize emails or topics',
        'report': 'Generate reports or analytics',
        'analysis': 'Analyze patterns or trends',
        'comparison': 'Compare emails or topics'
    }
    
    # Entity patterns
    DATE_PATTERNS = [
        r'\b(\d{4}-\d{2}-\d{2})\b',  # YYYY-MM-DD
        r'\b(\d{1,2}/\d{1,2}/\d{4})\b',  # MM/DD/YYYY
        r'\b(\d{1,2}/\d{1,2}/\d{2})\b',  # MM/DD/YY
        r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b',  # Month DD, YYYY
        r'\btoday\b',
        r'\byesterday\b',
        r'\blast\s+(week|month|year)\b',
        r'\bthis\s+(week|month|year)\b',
        r'\bQ[1-4]\b',  # Quarter
    ]
    
    EMAIL_PATTERN = r'\b[\w\.-]+@[\w\.-]+\.\w{2,}\b'
    NAME_PATTERN = r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b'  # Simple name pattern
    
    def __init__(self):
        """Initialize query understanding service"""
        self.date_regex = re.compile('|'.join(self.DATE_PATTERNS), re.IGNORECASE)
        self.email_regex = re.compile(self.EMAIL_PATTERN, re.IGNORECASE)
        self.name_regex = re.compile(self.NAME_PATTERN)
        
        logger.info("Query understanding service initialized")
    
    async def analyze_query(
        self,
        query: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Analyze user query to extract intent and entities
        
        Args:
            query: User query text
            conversation_history: Optional conversation history for context
            
        Returns:
            Analysis result with query type, entities, and intent
        """
        try:
            # Normalize query
            normalized_query = self._normalize_query(query)
            
            # Determine query type
            query_type = self._determine_query_type(normalized_query)
            
            # Extract entities
            entities = self._extract_entities(normalized_query)
            
            # Determine intent
            intent = self._determine_intent(normalized_query, query_type, entities)
            
            # Rewrite query if needed
            rewritten_query = self._rewrite_query(normalized_query, entities)
            
            # Generate query expansions
            expansions = self._generate_query_expansions(normalized_query, entities)
            
            return {
                'original_query': query,
                'normalized_query': normalized_query,
                'query_type': query_type,
                'intent': intent,
                'entities': entities,
                'rewritten_query': rewritten_query,
                'expansions': expansions,
                'confidence': self._calculate_confidence(normalized_query, query_type, entities)
            }
        
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            return {
                'original_query': query,
                'normalized_query': query,
                'query_type': 'search',
                'intent': 'find_emails',
                'entities': {},
                'rewritten_query': query,
                'expansions': [],
                'confidence': 0.5
            }
    
    def _normalize_query(self, query: str) -> str:
        """
        Normalize query text
        
        Args:
            query: Original query
            
        Returns:
            Normalized query
        """
        # Convert to lowercase
        normalized = query.lower().strip()
        
        # Remove extra whitespace
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Expand contractions
        contractions = {
            "don't": "do not",
            "won't": "will not",
            "can't": "cannot",
            "i'm": "i am",
            "it's": "it is",
            "that's": "that is"
        }
        
        for contraction, expansion in contractions.items():
            normalized = normalized.replace(contraction, expansion)
        
        return normalized
    
    def _determine_query_type(self, query: str) -> str:
        """
        Determine the type of query
        
        Args:
            query: Normalized query
            
        Returns:
            Query type
        """
        # Keywords for each query type
        type_keywords = {
            'summary': [
                'summarize', 'summary', 'summarize', 'overview',
                'brief', 'recap', 'what are the main points'
            ],
            'report': [
                'report', 'generate report', 'create report',
                'analytics', 'statistics', 'metrics', 'count'
            ],
            'analysis': [
                'analyze', 'analysis', 'trend', 'pattern',
                'insight', 'how many', 'how often'
            ],
            'comparison': [
                'compare', 'difference', 'versus', 'vs',
                'better', 'worse', 'more than', 'less than'
            ]
        }
        
        # Check for keywords
        for query_type, keywords in type_keywords.items():
            if any(keyword in query for keyword in keywords):
                return query_type
        
        # Default to search
        return 'search'
    
    def _extract_entities(self, query: str) -> Dict[str, Any]:
        """
        Extract entities from query
        
        Args:
            query: Normalized query
            
        Returns:
            Dictionary of extracted entities
        """
        entities = {
            'dates': [],
            'emails': [],
            'names': [],
            'topics': [],
            'keywords': [],
            'time_range': None
        }
        
        # Extract dates
        date_matches = self.date_regex.findall(query)
        entities['dates'] = [self._parse_date(match) for match in date_matches]
        entities['dates'] = [d for d in entities['dates'] if d is not None]
        
        # Determine time range
        entities['time_range'] = self._determine_time_range(query, entities['dates'])
        
        # Extract email addresses
        email_matches = self.email_regex.findall(query)
        entities['emails'] = email_matches
        
        # Extract names
        name_matches = self.name_regex.findall(query)
        entities['names'] = name_matches
        
        # Extract topics (common email-related terms)
        topic_keywords = [
            'budget', 'project', 'meeting', 'deadline', 'invoice',
            'contract', 'proposal', 'schedule', 'report', 'presentation',
            'quarter', 'monthly', 'weekly', 'urgent', 'important'
        ]
        entities['topics'] = [kw for kw in topic_keywords if kw in query]
        
        # Extract keywords (remove stop words)
        stop_words = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does',
            'did', 'will', 'would', 'could', 'should', 'may', 'might',
            'must', 'shall', 'can', 'need', 'want', 'i', 'you', 'we',
            'they', 'it', 'this', 'that', 'these', 'those', 'for', 'to',
            'from', 'with', 'by', 'on', 'in', 'at', 'about', 'of'
        }
        
        words = query.split()
        entities['keywords'] = [
            word for word in words
            if word not in stop_words and len(word) > 2
        ]
        
        return entities
    
    def _determine_intent(
        self,
        query: str,
        query_type: str,
        entities: Dict[str, Any]
    ) -> str:
        """
        Determine the user's intent
        
        Args:
            query: Normalized query
            query_type: Determined query type
            entities: Extracted entities
            
        Returns:
            Intent string
        """
        # Intent patterns
        if 'find' in query or 'search' in query or 'look for' in query:
            return 'find_emails'
        
        if 'show' in query or 'list' in query or 'display' in query:
            return 'list_emails'
        
        if 'count' in query or 'how many' in query:
            return 'count_emails'
        
        if 'from' in query and entities.get('emails'):
            return 'find_emails_from_sender'
        
        if 'about' in query or 'regarding' in query or 'related to' in query:
            return 'find_emails_about_topic'
        
        if 'sent' in query and 'date' in query:
            return 'find_emails_sent_on_date'
        
        if 'received' in query and 'date' in query:
            return 'find_emails_received_on_date'
        
        # Default intent based on query type
        intent_map = {
            'search': 'find_emails',
            'summary': 'summarize_emails',
            'report': 'generate_report',
            'analysis': 'analyze_emails',
            'comparison': 'compare_emails'
        }
        
        return intent_map.get(query_type, 'find_emails')
    
    def _rewrite_query(
        self,
        query: str,
        entities: Dict[str, Any]
    ) -> str:
        """
        Rewrite query for better search
        
        Args:
            query: Normalized query
            entities: Extracted entities
            
        Returns:
            Rewritten query
        """
        rewritten = query
        
        # Add time range if present
        if entities.get('time_range'):
            time_range = entities['time_range']
            if time_range['start'] and time_range['end']:
                rewritten += f" between {time_range['start']} and {time_range['end']}"
            elif time_range['start']:
                rewritten += f" after {time_range['start']}"
            elif time_range['end']:
                rewritten += f" before {time_range['end']}"
        
        # Add sender if email present
        if entities.get('emails'):
            sender = entities['emails'][0]
            rewritten += f" from {sender}"
        
        # Add topics if present
        if entities.get('topics'):
            topics = " and ".join(entities['topics'])
            rewritten += f" about {topics}"
        
        return rewritten
    
    def _generate_query_expansions(
        self,
        query: str,
        entities: Dict[str, Any]
    ) -> List[str]:
        """
        Generate alternative query expansions
        
        Args:
            query: Normalized query
            entities: Extracted entities
            
        Returns:
            List of expanded queries
        """
        expansions = []
        
        # Expand with synonyms
        synonyms = {
            'budget': ['financial', 'cost', 'expense', 'spending'],
            'meeting': ['appointment', 'conference', 'discussion'],
            'project': ['initiative', 'task', 'work'],
            'deadline': ['due date', 'target date', 'milestone']
        }
        
        for topic in entities.get('topics', []):
            if topic in synonyms:
                for synonym in synonyms[topic]:
                    expansions.append(query.replace(topic, synonym))
        
        # Expand with related terms
        if 'budget' in query:
            expansions.append(query.replace('budget', 'financial planning'))
        
        if 'meeting' in query:
            expansions.append(query.replace('meeting', 'conference call'))
        
        return expansions[:3]  # Limit to 3 expansions
    
    def _calculate_confidence(
        self,
        query: str,
        query_type: str,
        entities: Dict[str, Any]
    ) -> float:
        """
        Calculate confidence score for query understanding
        
        Args:
            query: Normalized query
            query_type: Determined query type
            entities: Extracted entities
            
        Returns:
            Confidence score (0-1)
        """
        confidence = 0.5  # Base confidence
        
        # Increase confidence if entities found
        if entities.get('dates'):
            confidence += 0.1
        if entities.get('emails'):
            confidence += 0.15
        if entities.get('topics'):
            confidence += 0.1
        if entities.get('keywords'):
            confidence += 0.05
        
        # Increase confidence for clear query types
        if query_type != 'search':
            confidence += 0.1
        
        # Cap at 1.0
        return min(confidence, 1.0)
    
    def _parse_date(self, date_str: str) -> Optional[str]:
        """
        Parse date string to ISO format
        
        Args:
            date_str: Date string
            
        Returns:
            ISO format date string or None
        """
        try:
            # Handle relative dates
            today = datetime.now()
            
            if 'today' in date_str.lower():
                return today.strftime('%Y-%m-%d')
            elif 'yesterday' in date_str.lower():
                return (today - timedelta(days=1)).strftime('%Y-%m-%d')
            elif 'last week' in date_str.lower():
                return (today - timedelta(weeks=1)).strftime('%Y-%m-%d')
            elif 'last month' in date_str.lower():
                return (today - timedelta(days=30)).strftime('%Y-%m-%d')
            elif 'last year' in date_str.lower():
                return (today - timedelta(days=365)).strftime('%Y-%m-%d')
            elif 'this week' in date_str.lower():
                return (today - timedelta(days=7)).strftime('%Y-%m-%d')
            elif 'this month' in date_str.lower():
                return (today - timedelta(days=30)).strftime('%Y-%m-%d')
            elif 'this year' in date_str.lower():
                return (today - timedelta(days=365)).strftime('%Y-%m-%d')
            elif 'q1' in date_str.lower():
                return f"{today.year}-01-01"
            elif 'q2' in date_str.lower():
                return f"{today.year}-04-01"
            elif 'q3' in date_str.lower():
                return f"{today.year}-07-01"
            elif 'q4' in date_str.lower():
                return f"{today.year}-10-01"
            
            # Try to parse various date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y']:
                try:
                    return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
                except ValueError:
                    continue
            
            return None
        
        except Exception:
            return None
    
    def _determine_time_range(
        self,
        query: str,
        dates: List[str]
    ) -> Optional[Dict[str, str]]:
        """
        Determine time range from query and extracted dates
        
        Args:
            query: Normalized query
            dates: Extracted dates
            
        Returns:
            Time range dict with 'start' and 'end'
        """
        if not dates:
            return None
        
        # If multiple dates, use first as start and last as end
        if len(dates) >= 2:
            return {
                'start': dates[0],
                'end': dates[-1]
            }
        
        # If single date, determine if it's start or end
        single_date = dates[0]
        
        if 'before' in query or 'until' in query:
            return {'end': single_date}
        elif 'after' in query or 'since' in query or 'from' in query:
            return {'start': single_date}
        else:
            # Assume it's a specific date
            return {
                'start': single_date,
                'end': single_date
            }
