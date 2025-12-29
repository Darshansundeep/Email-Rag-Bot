"""Email Connection model"""
from sqlalchemy import Column, String, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class EmailConnection(Base):
    """Email Connection model"""
    __tablename__ = "email_connections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)  # 'gmail', 'outlook', 'local'
    email_address = Column(String(255), nullable=False)
    display_name = Column(String(255))
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(DateTime(timezone=True))
    last_sync_at = Column(DateTime(timezone=True))
    sync_status = Column(String(50), default="active")  # 'active', 'syncing', 'error', 'paused'
    sync_error_message = Column(Text)
    total_emails = Column(Integer, default=0)
    last_email_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<EmailConnection(id={self.id}, provider={self.provider}, email={self.email_address})>"
