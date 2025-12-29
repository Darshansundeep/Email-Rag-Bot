"""LLM Configuration model"""
from sqlalchemy import Column, String, Text, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class LLMConfiguration(Base):
    """LLM Configuration model"""
    __tablename__ = "llm_configurations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)  # 'openai', 'anthropic', 'azure_openai', 'ollama'
    model_name = Column(String(100), nullable=False)
    api_endpoint = Column(Text)
    api_key_encrypted = Column(Text)
    embedding_model = Column(String(100))
    embedding_endpoint = Column(Text)
    embedding_key_encrypted = Column(Text)
    is_default = Column(Boolean, default=False)
    config_metadata = Column(JSONB)  # Additional provider-specific settings
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<LLMConfiguration(id={self.id}, provider={self.provider}, model={self.model_name})>"
