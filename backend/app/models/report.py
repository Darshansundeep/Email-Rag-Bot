"""Report model"""
from sqlalchemy import Column, String, Text, Integer, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import uuid

from app.core.database import Base


class Report(Base):
    """Report model"""
    __tablename__ = "reports"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    report_type = Column(String(50))  # 'excel', 'powerpoint', 'pdf'
    title = Column(String(255))
    description = Column(Text)
    parameters = Column(JSONB)
    file_path = Column(Text)
    file_size_bytes = Column(Integer)
    status = Column(String(50))  # 'pending', 'processing', 'completed', 'failed'
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True))
    
    def __repr__(self):
        return f"<Report(id={self.id}, type={self.report_type}, title={self.title})>"
