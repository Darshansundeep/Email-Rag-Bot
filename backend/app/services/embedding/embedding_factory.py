"""Embedding factory for creating embedding services"""
import logging
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod

from .openai_service import OpenAIEmbeddingService
from .anthropic_service import AnthropicEmbeddingService
from .ollama_service import OllamaEmbeddingService

logger = logging.getLogger(__name__)


class BaseEmbeddingService(ABC):
    """Base class for embedding services"""
    
    @abstractmethod
    async def generate_embedding(self, text: str) -> list:
        """Generate embedding for a single text"""
        pass
    
    @abstractmethod
    async def generate_embeddings(self, texts: list) -> list:
        """Generate embeddings for multiple texts"""
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """Test connection to embedding service"""
        pass
    
    @abstractmethod
    def get_embedding_dimension(self) -> int:
        """Get embedding dimension"""
        pass
    
    @abstractmethod
    def get_model_name(self) -> str:
        """Get model name"""
        pass
    
    @abstractmethod
    async def close(self):
        """Close embedding service"""
        pass


class EmbeddingFactory:
    """Factory for creating embedding services"""
    
    @staticmethod
    def create_service(
        provider: str,
        config: Dict[str, Any]
    ) -> BaseEmbeddingService:
        """
        Create an embedding service based on provider
        
        Args:
            provider: Provider name ('openai', 'anthropic', 'ollama')
            config: Configuration dictionary
            
        Returns:
            Embedding service instance
            
        Raises:
            ValueError: If provider is not supported
        """
        provider = provider.lower()
        
        if provider == 'openai':
            return EmbeddingFactory._create_openai_service(config)
        
        elif provider == 'anthropic':
            return EmbeddingFactory._create_anthropic_service(config)
        
        elif provider == 'ollama':
            return EmbeddingFactory._create_ollama_service(config)
        
        else:
            raise ValueError(
                f"Unsupported embedding provider: {provider}. "
                f"Supported providers: openai, anthropic, ollama"
            )
    
    @staticmethod
    def _create_openai_service(config: Dict[str, Any]) -> OpenAIEmbeddingService:
        """Create OpenAI embedding service"""
        api_key = config.get('api_key')
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        model = config.get('model', OpenAIEmbeddingService.DEFAULT_MODEL)
        base_url = config.get('base_url')
        
        return OpenAIEmbeddingService(
            api_key=api_key,
            model=model,
            base_url=base_url
        )
    
    @staticmethod
    def _create_anthropic_service(config: Dict[str, Any]) -> AnthropicEmbeddingService:
        """Create Anthropic embedding service"""
        api_key = config.get('api_key')
        if not api_key:
            raise ValueError("Anthropic API key is required")
        
        model = config.get('model', AnthropicEmbeddingService.DEFAULT_MODEL)
        base_url = config.get('base_url')
        
        return AnthropicEmbeddingService(
            api_key=api_key,
            model=model,
            base_url=base_url
        )
    
    @staticmethod
    def _create_ollama_service(config: Dict[str, Any]) -> OllamaEmbeddingService:
        """Create Ollama embedding service"""
        model = config.get('model', OllamaEmbeddingService.DEFAULT_MODEL)
        base_url = config.get('base_url')
        
        return OllamaEmbeddingService(
            model=model,
            base_url=base_url
        )
    
    @staticmethod
    def get_default_config(provider: str) -> Dict[str, Any]:
        """
        Get default configuration for a provider
        
        Args:
            provider: Provider name
            
        Returns:
            Default configuration dictionary
        """
        provider = provider.lower()
        
        if provider == 'openai':
            return {
                'model': OpenAIEmbeddingService.DEFAULT_MODEL,
                'api_key': None,
                'base_url': None
            }
        
        elif provider == 'anthropic':
            return {
                'model': AnthropicEmbeddingService.DEFAULT_MODEL,
                'api_key': None,
                'base_url': None
            }
        
        elif provider == 'ollama':
            return {
                'model': OllamaEmbeddingService.DEFAULT_MODEL,
                'base_url': 'http://localhost:11434'
            }
        
        else:
            raise ValueError(f"Unknown provider: {provider}")
    
    @staticmethod
    def validate_config(provider: str, config: Dict[str, Any]) -> bool:
        """
        Validate configuration for a provider
        
        Args:
            provider: Provider name
            config: Configuration dictionary
            
        Returns:
            True if valid, False otherwise
        """
        try:
            EmbeddingFactory.create_service(provider, config)
            return True
        except ValueError:
            return False
        except Exception:
            return False
