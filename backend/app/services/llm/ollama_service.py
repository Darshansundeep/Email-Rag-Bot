"""Ollama LLM service for local model inference"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
import httpx
import asyncio
import json
from datetime import datetime

logger = logging.getLogger(__name__)


class OllamaLLMService:
    """Service for LLM chat completion using Ollama (local models)"""
    
    SUPPORTED_MODELS = {
        'llama2': {
            'max_tokens': 4096,
            'context_length': 4096
        },
        'llama2:13b': {
            'max_tokens': 4096,
            'context_length': 4096
        },
        'mistral': {
            'max_tokens': 8192,
            'context_length': 8192
        },
        'mistral:7b': {
            'max_tokens': 8192,
            'context_length': 8192
        },
        'gemma': {
            'max_tokens': 8192,
            'context_length': 8192
        },
        'gemma:7b': {
            'max_tokens': 8192,
            'context_length': 8192
        },
        'phi': {
            'max_tokens': 2048,
            'context_length': 2048
        },
        'tinyllama': {
            'max_tokens': 2048,
            'context_length': 2048
        }
    }
    
    DEFAULT_MODEL = 'mistral'
    MAX_RETRIES = 2
    RETRY_DELAY = 2  # seconds
    DEFAULT_TEMPERATURE = 0.7
    DEFAULT_MAX_TOKENS = 1000
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = DEFAULT_MODEL
    ):
        """
        Initialize Ollama LLM service
        
        Args:
            base_url: Ollama API base URL
            model: Model name
        """
        self.base_url = base_url.rstrip('/')
        self.model = model
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=300.0  # Longer timeout for local inference
        )
        
        logger.info(f"Ollama LLM service initialized with model: {model} at {base_url}")
    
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
            Response dictionary with content and tokens
        """
        try:
            # Convert messages to prompt
            prompt = self._convert_messages_to_prompt(messages)
            
            # Estimate input tokens
            input_tokens = self._estimate_tokens(prompt)
            
            # Prepare request
            request_data = {
                "model": self.model,
                "prompt": prompt,
                "stream": stream,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }
            
            if stream:
                # For streaming
                response = await self.client.post(
                    "/api/generate",
                    json=request_data
                )
                
                return {
                    'stream': self._stream_response(response),
                    'input_tokens': input_tokens
                }
            else:
                # Non-streaming request
                response = await self.client.post(
                    "/api/generate",
                    json=request_data
                )
                response.raise_for_status()
                data = response.json()
                
                # Extract content
                content = data.get('response', '')
                
                # Estimate output tokens
                output_tokens = self._estimate_tokens_text(content)
                
                # Get actual token count if available
                actual_input_tokens = data.get('prompt_eval_count', input_tokens)
                actual_output_tokens = data.get('eval_count', output_tokens)
                
                return {
                    'content': content,
                    'input_tokens': actual_input_tokens,
                    'output_tokens': actual_output_tokens,
                    'total_tokens': actual_input_tokens + actual_output_tokens,
                    'cost': 0.0,  # Local models are free
                    'model': self.model,
                    'finish_reason': data.get('done_reason', 'stop')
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
            response: Ollama streaming response
            
        Yields:
            Response chunks
        """
        try:
            async for line in response.aiter_lines():
                if not line.strip():
                    continue
                
                try:
                    data = json.loads(line)
                    if 'response' in data:
                        yield data['response']
                    
                    # Check if done
                    if data.get('done', False):
                        break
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
    
    def _convert_messages_to_prompt(
        self,
        messages: List[Dict[str, str]]
    ) -> str:
        """
        Convert messages to prompt format
        
        Args:
            messages: List of message dictionaries
            
        Returns:
            Formatted prompt string
        """
        prompt_parts = []
        
        for msg in messages:
            role = msg.get('role')
            content = msg.get('content')
            
            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':
                prompt_parts.append(f"User: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")
        
        # Add final assistant prompt
        prompt_parts.append("Assistant:")
        
        return "\n\n".join(prompt_parts)
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate tokens in text (Ollama doesn't provide tokenization)
        
        Args:
            text: Input text
            
        Returns:
            Estimated token count
        """
        # Rough estimate: ~4 characters per token for most models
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
    
    async def test_connection(self) -> bool:
        """
        Test connection to Ollama API
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Check if Ollama is running
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            
            # Check if model is available
            models = response.json().get('models', [])
            model_names = [m.get('name', '') for m in models]
            
            if not any(self.model in name for name in model_names):
                logger.warning(f"Model {self.model} not found in Ollama")
                return False
            
            return True
        
        except Exception as e:
            logger.error(f"Ollama connection test failed: {e}")
            return False
    
    async def list_available_models(self) -> List[str]:
        """
        List available models in Ollama
        
        Returns:
            List of model names
        """
        try:
            response = await self.client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            
            return [model.get('name', '') for model in data.get('models', [])]
        
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
    
    async def pull_model(self, model_name: str) -> bool:
        """
        Pull a model from Ollama registry
        
        Args:
            model_name: Name of model to pull
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Pulling model: {model_name}")
            
            response = await self.client.post(
                "/api/pull",
                json={"name": model_name}
            )
            
            response.raise_for_status()
            logger.info(f"Successfully pulled model: {model_name}")
            return True
        
        except Exception as e:
            logger.error(f"Error pulling model {model_name}: {e}")
            return False
    
    def get_model_name(self) -> str:
        """Get model name"""
        return self.model
    
    def get_max_tokens(self) -> int:
        """Get maximum tokens for current model"""
        model_config = self.SUPPORTED_MODELS.get(self.model, {})
        return model_config.get('max_tokens', 2048)
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information"""
        model_config = self.SUPPORTED_MODELS.get(self.model, {})
        return {
            'model': self.model,
            'max_tokens': model_config.get('max_tokens', 2048),
            'context_length': model_config.get('context_length', 2048),
            'local': True,
            'cost': 0.0
        }
    
    async def close(self):
        """Close Ollama client"""
        await self.client.aclose()
        logger.info("Ollama LLM service closed")
