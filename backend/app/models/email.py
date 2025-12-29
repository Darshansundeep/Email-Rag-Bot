"""Email model"""
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class Email(Base):
    """Email model"""
    __tablename__ = "emails"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    connection_id = Column(UUID(as_uuid=True), ForeignKey("email_connections.id", ondelete="CASCADE"), nullable=False, index=True)
    external_id = Column(String(255))  # Provider's email ID
    subject = Column(Text)
    sender = Column(String(255))
    sender_email = Column(String(255))
    recipients = Column(ARRAY(String))
    cc = Column(ARRAY(String))
    bcc = Column(ARRAY(String))
    sent_date = Column(DateTime(timezone=True))
    received_date = Column(DateTime(timezone=True), index=True)
    folder = Column(String(100))
    has_attachments = Column(Boolean, default=False)
    attachment_count = Column(Integer, default=0)
    size_bytes = Column(Integer)
    is_read = Column(Boolean)
    is_starred = Column(Boolean)
    labels = Column(ARRAY(String))
    thread_id = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<Email(id={self.id}, subject={self.subject})>"
