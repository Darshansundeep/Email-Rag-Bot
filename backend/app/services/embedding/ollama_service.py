"""Ollama local embedding service"""
import logging
from typing import List, Optional
import httpx
import asyncio

logger = logging.getLogger(__name__)


class OllamaEmbeddingService:
    """Service for generating embeddings using Ollama (local models)"""
    
    SUPPORTED_MODELS = {
        'llama2': 4096,
        'llama2:13b': 5120,
        'mistral': 4096,
        'mistral:7b': 4096,
        'gemma': 2048,
        'gemma:2b': 2048,
        'nomic-embed-text': 768,
        'mxbai-embed-large': 1024
    }
    
    DEFAULT_MODEL = 'nomic-embed-text'
    BATCH_SIZE = 50
    MAX_RETRIES = 3
    RETRY_DELAY = 1  # seconds
    
    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        base_url: Optional[str] = None
    ):
        """
        Initialize Ollama embedding service
        
        Args:
            model: Ollama model name
            base_url: Ollama API base URL (default: http://localhost:11434)
        """
        self.model = model
        self.base_url = base_url or "http://localhost:11434"
        
        # Get embedding dimension from model
        if model in self.SUPPORTED_MODELS:
            self.embedding_dimension = self.SUPPORTED_MODELS[model]
        else:
            # Try to get dimension from model name
            self.embedding_dimension = 768  # Default fallback
            logger.warning(
                f"Unknown model: {model}. Using default dimension: {self.embedding_dimension}"
            )
        
        # Initialize HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=120.0  # Longer timeout for local models
        )
        
        logger.info(f"Ollama embedding service initialized with model: {model}")
    
    async def generate_embedding(
        self,
        text: str
    ) -> List[float]:
        """
        Generate embedding for a single text
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        embeddings = await self.generate_embeddings([text])
        return embeddings[0] if embeddings else []
    
    async def generate_embeddings(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts with batching
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        all_embeddings = []
        
        # Process in batches
        for i in range(0, len(texts), self.BATCH_SIZE):
            batch = texts[i:i + self.BATCH_SIZE]
            batch_embeddings = await self._generate_batch_with_retry(batch)
            all_embeddings.extend(batch_embeddings)
            
            logger.debug(f"Generated embeddings for batch {i//self.BATCH_SIZE + 1}")
        
        logger.info(f"Generated {len(all_embeddings)} embeddings using {self.model}")
        return all_embeddings
    
    async def _generate_batch_with_retry(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Generate embeddings for a batch with retry logic
        
        Args:
            texts: Batch of texts
            
        Returns:
            List of embedding vectors
        """
        for attempt in range(self.MAX_RETRIES):
            try:
                # Ollama API supports multiple embeddings in one request
                response = await self.client.post(
                    "/api/embed",
                    json={
                        "model": self.model,
                        "input": texts
                    }
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Ollama returns embeddings in different format
                if "embeddings" in data:
                    return data["embeddings"]
                elif "embedding" in data:
                    # Single embedding returned
                    return [data["embedding"]]
                else:
                    logger.error(f"Unexpected response format: {data}")
                    return []
            
            except httpx.HTTPError as e:
                logger.warning(
                    f"Attempt {attempt + 1}/{self.MAX_RETRIES} failed: {e}"
                )
                
                if attempt < self.MAX_RETRIES - 1:
                    # Exponential backoff
                    delay = self.RETRY_DELAY * (2 ** attempt)
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"Failed to generate embeddings after {self.MAX_RETRIES} attempts")
                    raise
            
            except Exception as e:
                logger.error(f"Error generating embeddings: {e}")
                raise
        
        return []
    
    async def test_connection(self) -> bool:
        """
        Test connection to Ollama API
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Check if Ollama is running
            response = await self.client.get("/api/tags")
            
            if response.status_code == 200:
                # Check if model is available
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                
                # Check if our model is available (with or without tag)
                model_available = any(
                    self.model in name or name.startswith(self.model + ":")
                    for name in model_names
                )
                
                if not model_available:
                    logger.warning(
                        f"Model '{self.model}' not found in Ollama. "
                        f"Available models: {model_names}"
                    )
                    # Try to pull the model
                    logger.info(f"Attempting to pull model '{self.model}'...")
                    await self._pull_model()
                
                return True
            else:
                logger.error(f"Ollama returned status code: {response.status_code}")
                return False
        
        except Exception as e:
            logger.error(f"Ollama connection test failed: {e}")
            return False
    
    async def _pull_model(self):
        """
        Pull the embedding model from Ollama
        
        Raises:
            Exception if pull fails
        """
        try:
            logger.info(f"Pulling model '{self.model}' from Ollama...")
            response = await self.client.post(
                "/api/pull",
                json={"name": self.model},
                timeout=600.0  # 10 minutes timeout for pulling large models
            )
            
            response.raise_for_status()
            logger.info(f"Successfully pulled model '{self.model}'")
        
        except Exception as e:
            logger.error(f"Failed to pull model '{self.model}': {e}")
            raise
    
    def get_embedding_dimension(self) -> int:
        """
        Get dimension of embeddings generated by this service
        
        Returns:
            Embedding dimension
        """
        return self.embedding_dimension
    
    def get_model_name(self) -> str:
        """
        Get model name
        
        Returns:
            Model name
        """
        return self.model
    
    async def close(self):
        """Close Ollama client"""
        await self.client.aclose()
        logger.info("Ollama embedding service closed")
