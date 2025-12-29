"""LLM factory for creating LLM service instances"""
from typing import Dict, Any
from app.services.llm.openai_service import OpenAILLMService
from app.services.llm.anthropic_service import AnthropicLLMService
from app.services.llm.ollama_service import OllamaLLMService
import logging

logger = logging.getLogger(__name__)


class LLMFactory:
    """Factory for creating LLM service instances"""
    
    SUPPORTED_PROVIDERS = {
        'openai': OpenAILLMService,
        'anthropic': AnthropicLLMService,
        'ollama': OllamaLLMService
    }
    
    @staticmethod
    def create_service(
        provider: str,
        config: Dict[str, Any]
    ) -> Any:
        """
        Create LLM service instance
        
        Args:
            provider: Provider name ('openai', 'anthropic', 'ollama')
            config: Configuration dictionary with provider-specific settings
            
        Returns:
            LLM service instance
            
        Raises:
            ValueError: If provider is not supported
        """
        provider = provider.lower()
        
        if provider not in LLMFactory.SUPPORTED_PROVIDERS:
            raise ValueError(
                f"Unsupported LLM provider: {provider}. "
                f"Supported providers: {list(LLMFactory.SUPPORTED_PROVIDERS.keys())}"
            )
        
        service_class = LLMFactory.SUPPORTED_PROVIDERS[provider]
        
        try:
            if provider == 'openai':
                service = service_class(
                    api_key=config.get('api_key'),
                    model=config.get('model', OpenAILLMService.DEFAULT_MODEL),
                    base_url=config.get('base_url')
                )
            
            elif provider == 'anthropic':
                service = service_class(
                    api_key=config.get('api_key'),
                    model=config.get('model', AnthropicLLMService.DEFAULT_MODEL),
                    base_url=config.get('base_url')
                )
            
            elif provider == 'ollama':
                service = service_class(
                    base_url=config.get('base_url', 'http://localhost:11434'),
                    model=config.get('model', OllamaLLMService.DEFAULT_MODEL)
                )
            
            logger.info(f"Created {provider} LLM service")
            return service
        
        except Exception as e:
            logger.error(f"Error creating {provider} LLM service: {e}")
            raise
    
    @staticmethod
    def get_supported_providers() -> list[str]:
        """
        Get list of supported LLM providers
        
        Returns:
            List of provider names
        """
        return list(LLMFactory.SUPPORTED_PROVIDERS.keys())
    
    @staticmethod
    def get_supported_models(provider: str) -> list[str]:
        """
        Get list of supported models for a provider
        
        Args:
            provider: Provider name
            
        Returns:
            List of model names
        """
        provider = provider.lower()
        
        if provider == 'openai':
            return list(OpenAILLMService.SUPPORTED_MODELS.keys())
        elif provider == 'anthropic':
            return list(AnthropicLLMService.SUPPORTED_MODELS.keys())
        elif provider == 'ollama':
            return list(OllamaLLMService.SUPPORTED_MODELS.keys())
        else:
            return []
