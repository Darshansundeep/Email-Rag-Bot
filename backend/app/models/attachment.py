"""Attachment model"""
from sqlalchemy import Column, String, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class Attachment(Base):
    """Attachment model"""
    __tablename__ = "attachments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email_id = Column(UUID(as_uuid=True), ForeignKey("emails.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255))
    content_type = Column(String(100))
    size_bytes = Column(Integer)
    storage_path = Column(Text)
    extracted_text = Column(Text)
    embedding_status = Column(String(50))  # 'pending', 'completed', 'failed'
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Attachment(id={self.id}, filename={self.filename})>"
