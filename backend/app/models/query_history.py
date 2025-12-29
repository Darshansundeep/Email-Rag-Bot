"""Query History model"""
from sqlalchemy import Column, Text, String, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class QueryHistory(Base):
    """Query History model"""
    __tablename__ = "query_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    query_text = Column(Text, nullable=False)
    query_type = Column(String(50))  # 'search', 'summary', 'analytics'
    response_text = Column(Text)
    response_metadata = Column(JSONB)
    processing_time_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<QueryHistory(id={self.id}, query={self.query_text[:50]}...)>"
