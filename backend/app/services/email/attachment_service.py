"""Attachment handling service for email integration"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import os
import hashlib
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.attachment import Attachment
from app.models.email import Email
from app.core.config import settings

logger = logging.getLogger(__name__)


class AttachmentService:
    """Service for handling email attachments"""
    
    def __init__(self):
        self.storage_path = settings.ATTACHMENT_STORAGE_PATH
        self._ensure_storage_directory()
    
    def _ensure_storage_directory(self):
        """Ensure attachment storage directory exists"""
        os.makedirs(self.storage_path, exist_ok=True)
        logger.info(f"Attachment storage directory: {self.storage_path}")
    
    def _generate_storage_path(
        self,
        email_id: str,
        filename: str
    ) -> str:
        """
        Generate storage path for attachment
        
        Args:
            email_id: Email ID
            filename: Attachment filename
            
        Returns:
            Storage path for the attachment
        """
        # Create subdirectory based on email ID to avoid too many files in one directory
        email_hash = hashlib.md5(email_id.encode()).hexdigest()[:2]
        subdir = os.path.join(self.storage_path, email_hash)
        os.makedirs(subdir, exist_ok=True)
        
        # Sanitize filename
        safe_filename = self._sanitize_filename(filename)
        storage_path = os.path.join(subdir, safe_filename)
        
        return storage_path
    
    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename for safe storage
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove path separators and special characters
        safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_"
        safe_filename = "".join(c if c in safe_chars else '_' for c in filename)
        
        # Limit filename length
        if len(safe_filename) > 255:
            name, ext = os.path.splitext(safe_filename)
            safe_filename = name[:255-len(ext)] + ext
        
        return safe_filename
    
    async def save_attachment(
        self,
        email_id: str,
        user_id: str,
        filename: str,
        content_type: str,
        content: bytes
    ) -> Dict[str, Any]:
        """
        Save attachment to storage
        
        Args:
            email_id: Email ID
            user_id: User ID
            filename: Attachment filename
            content_type: MIME type
            content: Attachment content as bytes
            
        Returns:
            Dictionary containing storage path and metadata
        """
        try:
            # Generate storage path
            storage_path = self._generate_storage_path(email_id, filename)
            
            # Write content to file
            with open(storage_path, 'wb') as f:
                f.write(content)
            
            # Get file size
            size_bytes = len(content)
            
            logger.info(
                f"Saved attachment {filename} ({size_bytes} bytes) "
                f"to {storage_path}"
            )
            
            return {
                "storage_path": storage_path,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes
            }
        except Exception as e:
            logger.error(f"Error saving attachment {filename}: {str(e)}")
            raise
    
    async def extract_text_from_attachment(
        self,
        storage_path: str,
        content_type: str
    ) -> Optional[str]:
        """
        Extract text from attachment
        
        Args:
            storage_path: Path to attachment file
            content_type: MIME type of attachment
            
        Returns:
            Extracted text or None if not supported
        """
        try:
            content_type_lower = content_type.lower()
            
            # PDF extraction
            if 'pdf' in content_type_lower:
                return await self._extract_text_from_pdf(storage_path)
            
            # DOCX extraction
            elif 'wordprocessingml' in content_type_lower or 'docx' in content_type_lower:
                return await self._extract_text_from_docx(storage_path)
            
            # Plain text
            elif 'text/plain' in content_type_lower:
                return await self._extract_text_from_plain(storage_path)
            
            # HTML
            elif 'text/html' in content_type_lower:
                return await self._extract_text_from_html(storage_path)
            
            # Image OCR (placeholder - would need OCR library)
            elif content_type_lower.startswith('image/'):
                logger.info(f"OCR not implemented for image: {storage_path}")
                return None
            
            else:
                logger.info(f"Unsupported content type for text extraction: {content_type}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting text from {storage_path}: {str(e)}")
            return None
    
    async def _extract_text_from_pdf(self, file_path: str) -> Optional[str]:
        """Extract text from PDF file"""
        try:
            import PyPDF2
            text = ""
            
            with open(file_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                num_pages = len(pdf_reader.pages)
                
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
            
            logger.info(f"Extracted text from PDF: {file_path}")
            return text.strip()
        except ImportError:
            logger.warning("PyPDF2 not installed. PDF text extraction disabled.")
            return None
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {str(e)}")
            return None
    
    async def _extract_text_from_docx(self, file_path: str) -> Optional[str]:
        """Extract text from DOCX file"""
        try:
            from docx import Document
            
            doc = Document(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            logger.info(f"Extracted text from DOCX: {file_path}")
            return text.strip()
        except ImportError:
            logger.warning("python-docx not installed. DOCX text extraction disabled.")
            return None
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {str(e)}")
            return None
    
    async def _extract_text_from_plain(self, file_path: str) -> Optional[str]:
        """Extract text from plain text file"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
            
            logger.info(f"Extracted text from plain text: {file_path}")
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from plain text: {str(e)}")
            return None
    
    async def _extract_text_from_html(self, file_path: str) -> Optional[str]:
        """Extract text from HTML file"""
        try:
            from bs4 import BeautifulSoup
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            text = soup.get_text(separator='\n')
            
            logger.info(f"Extracted text from HTML: {file_path}")
            return text.strip()
        except ImportError:
            logger.warning("beautifulsoup4 not installed. HTML text extraction disabled.")
            return None
        except Exception as e:
            logger.error(f"Error extracting text from HTML: {str(e)}")
            return None
    
    async def create_attachment_record(
        self,
        db: AsyncSession,
        email_id: str,
        user_id: str,
        attachment_data: Dict[str, Any],
        extracted_text: Optional[str] = None
    ) -> Attachment:
        """
        Create attachment record in database
        
        Args:
            db: Database session
            email_id: Email ID
            user_id: User ID
            attachment_data: Attachment metadata
            extracted_text: Extracted text from attachment
            
        Returns:
            Created Attachment record
        """
        try:
            attachment = Attachment(
                user_id=user_id,
                email_id=email_id,
                filename=attachment_data.get('filename'),
                content_type=attachment_data.get('content_type'),
                size_bytes=attachment_data.get('size_bytes'),
                storage_path=attachment_data.get('storage_path'),
                extracted_text=extracted_text,
                embedding_status='pending'
            )
            
            db.add(attachment)
            await db.commit()
            await db.refresh(attachment)
            
            logger.info(f"Created attachment record: {attachment.id}")
            return attachment
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error creating attachment record: {str(e)}")
            raise
    
    async def get_attachment_by_id(
        self,
        db: AsyncSession,
        attachment_id: str
    ) -> Optional[Attachment]:
        """
        Get attachment by ID
        
        Args:
            db: Database session
            attachment_id: Attachment ID
            
        Returns:
            Attachment record or None
        """
        try:
            result = await db.execute(
                select(Attachment).where(Attachment.id == attachment_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting attachment {attachment_id}: {str(e)}")
            return None
    
    async def get_attachments_by_email(
        self,
        db: AsyncSession,
        email_id: str
    ) -> List[Attachment]:
        """
        Get all attachments for an email
        
        Args:
            db: Database session
            email_id: Email ID
            
        Returns:
            List of Attachment records
        """
        try:
            result = await db.execute(
                select(Attachment).where(Attachment.email_id == email_id)
            )
            return result.scalars().all()
        except Exception as e:
            logger.error(f"Error getting attachments for email {email_id}: {str(e)}")
            return []
    
    async def delete_attachment(
        self,
        db: AsyncSession,
        attachment_id: str
    ) -> bool:
        """
        Delete attachment record and file
        
        Args:
            db: Database session
            attachment_id: Attachment ID
            
        Returns:
            True if deleted successfully
        """
        try:
            attachment = await self.get_attachment_by_id(db, attachment_id)
            if not attachment:
                return False
            
            # Delete file from storage
            if attachment.storage_path and os.path.exists(attachment.storage_path):
                os.remove(attachment.storage_path)
                logger.info(f"Deleted attachment file: {attachment.storage_path}")
            
            # Delete database record
            await db.delete(attachment)
            await db.commit()
            
            logger.info(f"Deleted attachment record: {attachment_id}")
            return True
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error deleting attachment {attachment_id}: {str(e)}")
            return False
    
    async def update_embedding_status(
        self,
        db: AsyncSession,
        attachment_id: str,
        status: str
    ) -> bool:
        """
        Update attachment embedding status
        
        Args:
            db: Database session
            attachment_id: Attachment ID
            status: New embedding status ('pending', 'completed', 'failed')
            
        Returns:
            True if updated successfully
        """
        try:
            attachment = await self.get_attachment_by_id(db, attachment_id)
            if not attachment:
                return False
            
            attachment.embedding_status = status
            await db.commit()
            
            logger.info(f"Updated attachment {attachment_id} embedding status to {status}")
            return True
            
        except Exception as e:
            await db.rollback()
            logger.error(f"Error updating embedding status: {str(e)}")
            return False
    
    async def get_attachment_content(
        self,
        storage_path: str
    ) -> Optional[bytes]:
        """
        Read attachment content from storage
        
        Args:
            storage_path: Path to attachment file
            
        Returns:
            Attachment content as bytes or None
        """
        try:
            if not os.path.exists(storage_path):
                logger.warning(f"Attachment file not found: {storage_path}")
                return None
            
            with open(storage_path, 'rb') as f:
                content = f.read()
            
            return content
        except Exception as e:
            logger.error(f"Error reading attachment {storage_path}: {str(e)}")
            return None
