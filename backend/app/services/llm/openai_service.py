"""OpenAI LLM service for chat completion"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import AsyncOpenAI
import tiktoken
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class OpenAILLMService:
    """Service for LLM chat completion using OpenAI API"""
    
    SUPPORTED_MODELS = {
        'gpt-4': {
            'max_tokens': 8192,
            'input_cost_per_1k': 0.03,
            'output_cost_per_1k': 0.06
        },
        'gpt-4-turbo': {
            'max_tokens': 128000,
            'input_cost_per_1k': 0.01,
            'output_cost_per_1k': 0.03
        },
        'gpt-4o': {
            'max_tokens': 128000,
            'input_cost_per_1k': 0.005,
            'output_cost_per_1k': 0.015
        },
        'gpt-4o-mini': {
            'max_tokens': 128000,
            'input_cost_per_1k': 0.00015,
            'output_cost_per_1k': 0.0006
        },
        'gpt-3.5-turbo': {
            'max_tokens': 16385,
            'input_cost_per_1k': 0.0005,
            'output_cost_per_1k': 0.0015
        }
    }
    
    DEFAULT_MODEL = 'gpt-4o-mini'
    MAX_RETRIES = 3
    RETRY_DELAY = 1  # seconds
    DEFAULT_TEMPERATURE = 0.7
    DEFAULT_MAX_TOKENS = 1000
    
    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        base_url: Optional[str] = None
    ):
        """
        Initialize OpenAI LLM service
        
        Args:
            api_key: OpenAI API key
            model: Model name
            base_url: Custom API endpoint URL (optional)
        """
        if model not in self.SUPPORTED_MODELS:
            raise ValueError(
                f"Unsupported model: {model}. "
                f"Supported models: {list(self.SUPPORTED_MODELS.keys())}"
            )
        
        self.api_key = api_key
        self.model = model
        self.model_config = self.SUPPORTED_MODELS[model]
        
        # Initialize async client
        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url
        )
        
        # Initialize tokenizer for token counting
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fallback to cl100k_base encoding for newer models
            self.encoding = tiktoken.get_encoding("cl100k_base")
        
        logger.info(f"OpenAI LLM service initialized with model: {model}")
    
    async def generate_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Generate chat completion
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            Response dictionary with content, tokens, and cost
        """
        try:
            # Count input tokens
            input_tokens = self._count_tokens(messages)
            
            # Make API request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                # For streaming, return generator
                return {
                    'stream': self._stream_response(response),
                    'input_tokens': input_tokens
                }
            else:
                # For non-streaming, extract content
                content = response.choices[0].message.content
                output_tokens = self._count_tokens_text(content)
                
                # Calculate cost
                cost = self._calculate_cost(input_tokens, output_tokens)
                
                return {
                    'content': content,
                    'input_tokens': input_tokens,
                    'output_tokens': output_tokens,
                    'total_tokens': input_tokens + output_tokens,
                    'cost': cost,
                    'model': self.model,
                    'finish_reason': response.choices[0].finish_reason
                }
        
        except Exception as e:
            logger.error(f"Error generating completion: {e}")
            raise
    
    async def _stream_response(
        self,
        response
    ) -> AsyncGenerator[str, None]:
        """
        Stream response chunks
        
        Args:
            response: OpenAI streaming response
            
        Yields:
            Response chunks
        """
        try:
            async for chunk in response:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            logger.error(f"Error streaming response: {e}")
            raise
    
    async def generate_completion_with_retry(
        self,
        messages: List[Dict[str, str]],
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Generate completion with retry logic
        
        Args:
            messages: List of message dictionaries
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            Response dictionary
        """
        last_exception = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                return await self.generate_completion(
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream
                )
            
            except Exception as e:
                last_exception = e
                logger.warning(
                    f"Attempt {attempt + 1}/{self.MAX_RETRIES} failed: {e}"
                )
                
                if attempt < self.MAX_RETRIES - 1:
                    # Exponential backoff
                    delay = self.RETRY_DELAY * (2 ** attempt)
                    await asyncio.sleep(delay)
        
        logger.error(f"Failed to generate completion after {self.MAX_RETRIES} attempts")
        raise last_exception
    
    def _count_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        Count tokens in messages
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Token count
        """
        try:
            # Convert messages to text for tokenization
            text = "\n".join([msg['content'] for msg in messages])
            return len(self.encoding.encode(text))
        except Exception as e:
            logger.warning(f"Error counting tokens: {e}")
            # Fallback: estimate tokens (1 token ≈ 4 characters)
            return len(text) // 4
    
    def _count_tokens_text(self, text: str) -> int:
        """
        Count tokens in text
        
        Args:
            text: Input text
            
        Returns:
            Token count
        """
        try:
            return len(self.encoding.encode(text))
        except Exception as e:
            logger.warning(f"Error counting tokens: {e}")
            # Fallback estimate
            return len(text) // 4
    
    def _calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        Calculate API cost
        
        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            
        Returns:
            Cost in USD
        """
        input_cost = (input_tokens / 1000) * self.model_config['input_cost_per_1k']
        output_cost = (output_tokens / 1000) * self.model_config['output_cost_per_1k']
        return input_cost + output_cost
    
    async def test_connection(self) -> bool:
        """
        Test connection to OpenAI API
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            response = await self.generate_completion(
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5
            )
            return 'content' in response
        except Exception as e:
            logger.error(f"OpenAI connection test failed: {e}")
            return False
    
    def get_model_name(self) -> str:
        """Get model name"""
        return self.model
    
    def get_max_tokens(self) -> int:
        """Get maximum tokens for current model"""
        return self.model_config['max_tokens']
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        return {
            'model': self.model,
            'max_tokens': self.model_config['max_tokens'],
            'input_cost_per_1k': self.model_config['input_cost_per_1k'],
            'output_cost_per_1k': self.model_config['output_cost_per_1k']
        }
    
    async def close(self):
        """Close OpenAI client"""
        await self.client.close()
        logger.info("OpenAI LLM service closed")
