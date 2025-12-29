"""Anthropic LLM service for chat completion"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
import httpx
import asyncio
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class AnthropicLLMService:
    """Service for LLM chat completion using Anthropic Claude API"""
    
    SUPPORTED_MODELS = {
        'claude-3-5-sonnet-20241022': {
            'max_tokens': 200000,
            'input_cost_per_1k': 0.003,
            'output_cost_per_1k': 0.015
        },
        'claude-3-opus-20240229': {
            'max_tokens': 200000,
            'input_cost_per_1k': 0.015,
            'output_cost_per_1k': 0.075
        },
        'claude-3-sonnet-20240229': {
            'max_tokens': 200000,
            'input_cost_per_1k': 0.003,
            'output_cost_per_1k': 0.015
        },
        'claude-3-haiku-20240307': {
            'max_tokens': 200000,
            'input_cost_per_1k': 0.00025,
            'output_cost_per_1k': 0.00125
        }
    }
    
    DEFAULT_MODEL = 'claude-3-5-sonnet-20241022'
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
        Initialize Anthropic LLM service
        
        Args:
            api_key: Anthropic API key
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
        self.base_url = base_url or "https://api.anthropic.com"
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            timeout=120.0
        )
        
        logger.info(f"Anthropic LLM service initialized with model: {model}")
    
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
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream response
            
        Returns:
            Response dictionary with content, tokens, and cost
        """
        try:
            # Convert messages to Anthropic format
            anthropic_messages = self._convert_messages(messages)
            
            # Count input tokens (estimate)
            input_tokens = self._estimate_tokens(messages)
            
            # Prepare request
            request_data = {
                "model": self.model,
                "messages": anthropic_messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            
            if stream:
                # For streaming, add stream flag
                request_data["stream"] = True
                response = await self.client.post(
                    "/v1/messages",
                    json=request_data
                )
                
                return {
                    'stream': self._stream_response(response),
                    'input_tokens': input_tokens
                }
            else:
                # Non-streaming request
                response = await self.client.post(
                    "/v1/messages",
                    json=request_data
                )
                response.raise_for_status()
                data = response.json()
                
                # Extract content
                content = data['content'][0]['text']
                
                # Get token usage from response
                usage = data.get('usage', {})
                input_tokens = usage.get('input_tokens', input_tokens)
                output_tokens = usage.get('output_tokens', self._estimate_tokens_text(content))
                
                # Calculate cost
                cost = self._calculate_cost(input_tokens, output_tokens)
                
                return {
                    'content': content,
                    'input_tokens': input_tokens,
                    'output_tokens': output_tokens,
                    'total_tokens': input_tokens + output_tokens,
                    'cost': cost,
                    'model': self.model,
                    'stop_reason': data.get('stop_reason')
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
            response: Anthropic streaming response
            
        Yields:
            Response chunks
        """
        try:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        break
                    
                    try:
                        data = json.loads(data_str)
                        if data.get('type') == 'content_block_delta':
                            delta = data.get('delta', {})
                            if 'text' in delta:
                                yield delta['text']
                    except json.JSONDecodeError:
                        continue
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
    
    def _convert_messages(
        self,
        messages: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """
        Convert OpenAI-style messages to Anthropic format
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Anthropic-formatted messages
        """
        anthropic_messages = []
        
        for msg in messages:
            role = msg.get('role')
            content = msg.get('content')
            
            # Anthropic uses 'user' and 'assistant' roles
            if role == 'system':
                # System message should be separate in Anthropic
                anthropic_messages.insert(0, {'role': 'user', 'content': f"System: {content}"})
            elif role in ['user', 'assistant']:
                anthropic_messages.append({
                    'role': role,
                    'content': content
                })
        
        return anthropic_messages
    
    def _estimate_tokens(self, messages: List[Dict[str, str]]) -> int:
        """
        Estimate tokens in messages (Anthropic doesn't provide tokenization)
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Estimated token count
        """
        # Anthropic uses ~4 characters per token estimate
        text = "\n".join([msg['content'] for msg in messages])
        return len(text) // 4
    
    def _estimate_tokens_text(self, text: str) -> int:
        """
        Estimate tokens in text
        
        Args:
            text: Input text
            
        Returns:
            Estimated token count
        """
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
        Test connection to Anthropic API
        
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
            logger.error(f"Anthropic connection test failed: {e}")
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
        """Close Anthropic client"""
        await self.client.aclose()
        logger.info("Anthropic LLM service closed")
