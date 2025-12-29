"""Response generation service for creating LLM responses"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from datetime import datetime

logger = logging.getLogger(__name__)


class ResponseGenerationService:
    """Service for generating responses using LLM with retrieved context"""
    
    RESPONSE_TYPES = {
        'answer': 'Direct answer to user query',
        'summary': 'Summary of emails or topics',
        'report': 'Detailed report with analytics',
        'analysis': 'Analysis with insights and trends'
    }
    
    DEFAULT_TEMPERATURE = 0.3
    DEFAULT_MAX_TOKENS = 1000
    DEFAULT_TOP_K = 5
    
    def __init__(self, llm_service: Any):
        """
        Initialize response generation service
        
        Args:
            llm_service: LLM service instance (OpenAI, Anthropic, or Ollama)
        """
        self.llm_service = llm_service
        logger.info("Response generation service initialized")
    
    async def generate_response(
        self,
        query: str,
        context: Dict[str, Any],
        response_type: str = 'answer',
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Generate response based on query and retrieved context
        
        Args:
            query: User query
            context: Retrieved context with emails and chunks
            response_type: Type of response to generate
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            Response dictionary with content, metadata, and citations
        """
        try:
            # Build prompt
            prompt = self._build_prompt(query, context, response_type)
            
            # Prepare messages
            messages = [
                {"role": "system", "content": self._get_system_prompt(response_type)},
                {"role": "user", "content": prompt}
            ]
            
            # Generate completion
            response = await self.llm_service.generate_completion_with_retry(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                # For streaming, return generator
                return {
                    'stream': response.get('stream'),
                    'response_type': response_type,
                    'query': query,
                    'context_metadata': context.get('metadata', {})
                }
            else:
                # Extract citations
                citations = self._extract_citations(response['content'], context)
                
                # Calculate confidence
                confidence = self._calculate_confidence(
                    response['content'],
                    context,
                    response_type
                )
                
                return {
                    'content': response['content'],
                    'response_type': response_type,
                    'query': query,
                    'citations': citations,
                    'confidence': confidence,
                    'metadata': {
                        'input_tokens': response.get('input_tokens', 0),
                        'output_tokens': response.get('output_tokens', 0),
                        'total_tokens': response.get('total_tokens', 0),
                        'cost': response.get('cost', 0.0),
                        'model': response.get('model', ''),
                        'finish_reason': response.get('finish_reason', ''),
                        'emails_retrieved': len(context.get('emails', [])),
                        'chunks_used': len(context.get('chunks', [])),
                        'generated_at': datetime.utcnow().isoformat()
                    },
                    'context_metadata': context.get('metadata', {})
                }
        
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise
    
    async def generate_summary(
        self,
        emails: List[Dict[str, Any]],
        summary_type: str = 'brief'
    ) -> Dict[str, Any]:
        """
        Generate summary of emails
        
        Args:
            emails: List of email dictionaries
            summary_type: Type of summary ('brief', 'detailed', 'bullet_points')
            
        Returns:
            Summary response
        """
        try:
            # Build summary prompt
            prompt = self._build_summary_prompt(emails, summary_type)
            
            messages = [
                {"role": "system", "content": "You are a helpful assistant that summarizes emails concisely and accurately."},
                {"role": "user", "content": prompt}
            ]
            
            # Generate summary
            response = await self.llm_service.generate_completion_with_retry(
                messages=messages,
                temperature=0.3,
                max_tokens=800
            )
            
            return {
                'summary': response['content'],
                'summary_type': summary_type,
                'email_count': len(emails),
                'metadata': {
                    'input_tokens': response.get('input_tokens', 0),
                    'output_tokens': response.get('output_tokens', 0),
                    'cost': response.get('cost', 0.0)
                }
            }
        
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            raise
    
    async def generate_report(
        self,
        query: str,
        emails: List[Dict[str, Any]],
        analytics: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate detailed report
        
        Args:
            query: User query
            emails: List of relevant emails
            analytics: Analytics data
            
        Returns:
            Report response
        """
        try:
            # Build report prompt
            prompt = self._build_report_prompt(query, emails, analytics)
            
            messages = [
                {"role": "system", "content": "You are a helpful assistant that generates detailed reports from email data."},
                {"role": "user", "content": prompt}
            ]
            
            # Generate report
            response = await self.llm_service.generate_completion_with_retry(
                messages=messages,
                temperature=0.4,
                max_tokens=1500
            )
            
            return {
                'report': response['content'],
                'query': query,
                'email_count': len(emails),
                'analytics': analytics,
                'metadata': {
                    'input_tokens': response.get('input_tokens', 0),
                    'output_tokens': response.get('output_tokens', 0),
                    'cost': response.get('cost', 0.0)
                }
            }
        
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            raise
    
    def _build_prompt(
        self,
        query: str,
        context: Dict[str, Any],
        response_type: str
    ) -> str:
        """
        Build prompt for LLM
        
        Args:
            query: User query
            context: Retrieved context
            response_type: Type of response
            
        Returns:
            Formatted prompt
        """
        # Format context
        context_text = self._format_context(context)
        
        # Build prompt based on response type
        if response_type == 'answer':
            prompt = f"""Based on the following email context, answer the user's query.

Query: {query}

Context:
{context_text}

Instructions:
- Provide a clear, direct answer to the query
- Reference specific emails when relevant
- Include email subjects and senders for context
- If information is not available in the context, state that clearly
- Be concise but thorough
- Format your response with bullet points when listing multiple items"""
        
        elif response_type == 'summary':
            prompt = f"""Summarize the following emails based on the user's query.

Query: {query}

Context:
{context_text}

Instructions:
- Provide a comprehensive summary
- Highlight key points and themes
- Mention important dates, people, or topics
- Organize information logically
- Keep summary concise but informative"""
        
        elif response_type == 'report':
            prompt = f"""Generate a detailed report based on the following email data.

Query: {query}

Context:
{context_text}

Instructions:
- Provide detailed analysis and insights
- Include statistics and patterns
- Highlight trends and important findings
- Structure the report with clear sections
- Use formatting (headers, bullet points) for readability"""
        
        elif response_type == 'analysis':
            prompt = f"""Analyze the following emails and provide insights.

Query: {query}

Context:
{context_text}

Instructions:
- Identify patterns and trends
- Provide actionable insights
- Highlight anomalies or unusual findings
- Consider relationships and connections
- Support your analysis with specific examples"""
        
        else:
            prompt = f"""Answer the user's query based on the email context.

Query: {query}

Context:
{context_text}

Provide a helpful and accurate response."""
        
        return prompt
    
    def _format_context(self, context: Dict[str, Any]) -> str:
        """
        Format context for prompt
        
        Args:
            context: Context dictionary
            
        Returns:
            Formatted context string
        """
        chunks = context.get('chunks', [])
        emails = context.get('emails', [])
        
        # Build email lookup
        email_lookup = {email['id']: email for email in emails}
        
        formatted_chunks = []
        
        for i, chunk in enumerate(chunks[:self.DEFAULT_TOP_K], 1):
            chunk_text = chunk.get('document', '')
            metadata = chunk.get('metadata', {})
            
            email_id = metadata.get('email_id')
            email = email_lookup.get(email_id, {})
            
            formatted_chunk = f"""Email {i}:
- Subject: {email.get('subject', 'N/A')}
- From: {email.get('sender', 'N/A')} ({email.get('sender_email', 'N/A')})
- Date: {email.get('received_date', 'N/A')}
- Content: {chunk_text[:500]}..."""
            
            formatted_chunks.append(formatted_chunk)
        
        return "\n\n".join(formatted_chunks)
    
    def _get_system_prompt(self, response_type: str) -> str:
        """
        Get system prompt based on response type
        
        Args:
            response_type: Type of response
            
        Returns:
            System prompt
        """
        base_prompt = """You are a helpful AI assistant for an email RAG (Retrieval-Augmented Generation) system.
Your task is to answer user queries based on retrieved email context.

Guidelines:
- Always base your answers on the provided context
- If the context doesn't contain relevant information, state that clearly
- Be accurate and avoid hallucinations
- Reference specific emails when providing information
- Maintain a professional and helpful tone
- Format responses clearly with appropriate structure"""
        
        type_specific = {
            'answer': "Provide direct, concise answers.",
            'summary': "Provide comprehensive summaries with key points.",
            'report': "Provide detailed reports with analysis and insights.",
            'analysis': "Provide analytical insights with patterns and trends."
        }
        
        return base_prompt + "\n" + type_specific.get(response_type, "")
    
    def _build_summary_prompt(
        self,
        emails: List[Dict[str, Any]],
        summary_type: str
    ) -> str:
        """
        Build summary prompt
        
        Args:
            emails: List of emails
            summary_type: Type of summary
            
        Returns:
            Summary prompt
        """
        # Format emails
        email_list = "\n\n".join([
            f"Email {i+1}:\n- Subject: {e.get('subject')}\n- From: {e.get('sender')}\n- Date: {e.get('received_date')}"
            for i, e in enumerate(emails[:10])
        ])
        
        instructions = {
            'brief': "Provide a brief 2-3 sentence summary of these emails.",
            'detailed': "Provide a detailed summary covering all key points, themes, and important information.",
            'bullet_points': "Provide a summary using bullet points highlighting the main information."
        }
        
        return f"""Summarize the following {len(emails)} emails.

{email_list}

Instructions:
{instructions.get(summary_type, 'Provide a clear and informative summary.')}"""
    
    def _build_report_prompt(
        self,
        query: str,
        emails: List[Dict[str, Any]],
        analytics: Dict[str, Any]
    ) -> str:
        """
        Build report prompt
        
        Args:
            query: User query
            emails: List of emails
            analytics: Analytics data
            
        Returns:
            Report prompt
        """
        # Format analytics
        analytics_text = "\n".join([
            f"- {key}: {value}"
            for key, value in analytics.items()
        ])
        
        return f"""Generate a detailed report based on the following query and email data.

Query: {query}

Emails Found: {len(emails)}

Analytics:
{analytics_text}

Instructions:
- Provide a comprehensive report with clear sections
- Include executive summary
- Present key findings and insights
- Highlight trends and patterns
- Support conclusions with data
- Use professional formatting"""
    
    def _extract_citations(
        self,
        response: str,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Extract email citations from response
        
        Args:
            response: Generated response
            context: Retrieved context
            
        Returns:
            List of citations
        """
        citations = []
        emails = context.get('emails', [])
        
        # Simple citation extraction based on email mentions
        for email in emails:
            subject = email.get('subject', '')
            sender = email.get('sender', '')
            
            # Check if email is mentioned in response
            if subject.lower() in response.lower() or sender.lower() in response.lower():
                citations.append({
                    'email_id': email.get('id'),
                    'subject': subject,
                    'sender': sender,
                    'date': email.get('received_date')
                })
        
        return citations
    
    def _calculate_confidence(
        self,
        response: str,
        context: Dict[str, Any],
        response_type: str
    ) -> float:
        """
        Calculate confidence score for response
        
        Args:
            response: Generated response
            context: Retrieved context
            response_type: Type of response
            
        Returns:
            Confidence score (0-1)
        """
        confidence = 0.7  # Base confidence
        
        # Increase confidence if context is available
        if context.get('emails'):
            confidence += 0.1
        
        # Increase confidence if response is substantial
        if len(response) > 100:
            confidence += 0.05
        
        # Increase confidence if citations found
        citations = self._extract_citations(response, context)
        if citations:
            confidence += 0.1
        
        # Adjust based on response type
        if response_type == 'answer':
            # Answers should be more confident
            confidence += 0.05
        elif response_type == 'summary':
            # Summaries are generally reliable
            confidence += 0.05
        
        return min(confidence, 1.0)
