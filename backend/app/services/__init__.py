"""Business Logic Services"""
from app.services.email import GmailService, OutlookService, LocalEmailParser, EmailSyncService
from app.services.email.attachment_service import AttachmentService
from app.services.email.chunker import EmailChunker
from app.services.email.preprocessor import EmailPreprocessor
from app.services.embedding import OpenAIEmbeddingService, AnthropicEmbeddingService, OllamaEmbeddingService, EmbeddingFactory
from app.services.retrieval import VectorSearchService, ContextAssemblyService, RerankerService
from app.services.rag_pipeline import RAGPipelineService, RAGPipelineFactory
from app.services.llm import OpenAILLMService, AnthropicLLMService, OllamaLLMService, LLMFactory
from app.services.query import QueryUnderstandingService, ResponseGenerationService, QueryService, ConversationManager, QueryAnalytics

__all__ = [
    # Email services
    "GmailService",
    "OutlookService",
    "LocalEmailParser",
    "EmailSyncService",
    "AttachmentService",
    "EmailChunker",
    "EmailPreprocessor",
    # Embedding services
    "OpenAIEmbeddingService",
    "AnthropicEmbeddingService",
    "OllamaEmbeddingService",
    "EmbeddingFactory",
    # RAG services
    "VectorSearchService",
    "ContextAssemblyService",
    "RerankerService",
    "RAGPipelineService",
    "RAGPipelineFactory",
    # LLM services
    "OpenAILLMService",
    "AnthropicLLMService",
    "OllamaLLMService",
    "LLMFactory",
    # Query services
    "QueryUnderstandingService",
    "ResponseGenerationService",
    "QueryService",
    "ConversationManager",
    "QueryAnalytics"
]
