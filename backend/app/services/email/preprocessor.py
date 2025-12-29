"""Email text extraction service"""
import email
import re
import logging
from email import policy
from email.message import EmailMessage
from html.parser import HTMLParser
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class HTMLTextExtractor(HTMLParser):
    """Custom HTML parser to extract text content"""
    
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_tags = {'script', 'style', 'meta', 'link'}
    
    def handle_starttag(self, tag, attrs):
        if tag in self.skip_tags:
            self.skip_data = True
    
    def handle_endtag(self, tag):
        if tag in self.skip_tags:
            self.skip_data = False
    
    def handle_data(self, data):
        if not getattr(self, 'skip_data', False):
            text = data.strip()
            if text:
                self.text_parts.append(text)
    
    def get_text(self) -> str:
        return ' '.join(self.text_parts)


class EmailPreprocessor:
    """Service for extracting and preprocessing email text content"""
    
    def __init__(self):
        self.html_parser = HTMLTextExtractor()
    
    async def extract_email_text(
        self,
        raw_email: bytes,
        email_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Extract plain text from email body and headers
        
        Args:
            raw_email: Raw email bytes
            email_data: Existing email data (subject, sender, etc.)
            
        Returns:
            Dictionary with extracted text and metadata
        """
        try:
            # Parse email message
            msg = email.message_from_bytes(raw_email, policy=policy.default)
            
            # Extract headers
            headers = self._extract_headers(msg)
            
            # Extract body text
            body_text = await self._extract_body_text(msg)
            
            # Combine all text
            full_text = self._combine_text(headers, body_text, email_data)
            
            return {
                'subject': headers.get('subject', ''),
                'sender': headers.get('sender', ''),
                'sender_email': headers.get('sender_email', ''),
                'recipients': headers.get('recipients', []),
                'cc': headers.get('cc', []),
                'bcc': headers.get('bcc', []),
                'date': headers.get('date', ''),
                'body_text': body_text,
                'full_text': full_text,
                'is_multipart': msg.is_multipart(),
                'content_type': msg.get_content_type()
            }
        except Exception as e:
            logger.error(f"Error extracting email text: {e}")
            raise
    
    def _extract_headers(self, msg: EmailMessage) -> Dict[str, Any]:
        """Extract email headers"""
        headers = {
            'subject': msg.get('subject', ''),
            'date': msg.get('date', ''),
        }
        
        # Parse sender
        from_header = msg.get('from', '')
        if from_header:
            sender_info = email.utils.parseaddr(from_header)
            headers['sender'] = sender_info[0] or sender_info[1]
            headers['sender_email'] = sender_info[1]
        
        # Parse recipients
        to_header = msg.get('to', '')
        if to_header:
            headers['recipients'] = [
                email.utils.parseaddr(addr)[1]
                for addr in to_header.split(',')
            ]
        
        # Parse CC
        cc_header = msg.get('cc', '')
        if cc_header:
            headers['cc'] = [
                email.utils.parseaddr(addr)[1]
                for addr in cc_header.split(',')
            ]
        
        # Parse BCC
        bcc_header = msg.get('bcc', '')
        if bcc_header:
            headers['bcc'] = [
                email.utils.parseaddr(addr)[1]
                for addr in bcc_header.split(',')
            ]
        
        return headers
    
    async def _extract_body_text(self, msg: EmailMessage) -> str:
        """
        Extract text from email body, handling HTML and multipart emails
        
        Args:
            msg: Email message object
            
        Returns:
            Extracted plain text
        """
        if msg.is_multipart():
            # Handle multipart emails
            return await self._extract_multipart_text(msg)
        else:
            # Handle single part email
            return await self._extract_single_part_text(msg)
    
    async def _extract_multipart_text(self, msg: EmailMessage) -> str:
        """Extract text from multipart email"""
        text_parts = []
        
        # Iterate through parts
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get('Content-Disposition', ''))
            
            # Skip attachments
            if 'attachment' in content_disposition:
                continue
            
            # Extract text from text/plain parts
            if content_type == 'text/plain':
                try:
                    payload = part.get_payload(decode=True)
                    if payload:
                        text = payload.decode('utf-8', errors='ignore')
                        text_parts.append(text)
                except Exception as e:
                    logger.warning(f"Error decoding text/plain part: {e}")
            
            # Extract text from text/html parts
            elif content_type == 'text/html':
                try:
                    payload = part.get_payload(decode=True)
                    if payload:
                        html_text = payload.decode('utf-8', errors='ignore')
                        plain_text = self._html_to_text(html_text)
                        text_parts.append(plain_text)
                except Exception as e:
                    logger.warning(f"Error decoding text/html part: {e}")
        
        # Combine all text parts
        combined_text = '\n\n'.join(text_parts)
        return self._clean_text(combined_text)
    
    async def _extract_single_part_text(self, msg: EmailMessage) -> str:
        """Extract text from single part email"""
        content_type = msg.get_content_type()
        
        try:
            payload = msg.get_payload(decode=True)
            if not payload:
                return ''
            
            # Decode payload
            text = payload.decode('utf-8', errors='ignore')
            
            # Convert HTML to plain text if needed
            if content_type == 'text/html':
                text = self._html_to_text(text)
            
            return self._clean_text(text)
        except Exception as e:
            logger.error(f"Error extracting single part text: {e}")
            return ''
    
    def _html_to_text(self, html: str) -> str:
        """
        Convert HTML to plain text using BeautifulSoup
        
        Args:
            html: HTML string
            
        Returns:
            Plain text
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style elements
            for script in soup(['script', 'style', 'meta', 'link']):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Clean up text
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text
        except Exception as e:
            logger.warning(f"Error converting HTML to text: {e}")
            # Fallback to simple regex-based extraction
            return re.sub(r'<[^>]+>', '', html)
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ''
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Remove special characters that might interfere with embeddings
        # Keep basic punctuation and alphanumeric characters
        text = re.sub(r'[^\w\s\.,!?;:\-\'"()]', ' ', text)
        
        # Remove multiple spaces again after cleaning
        text = re.sub(r'\s+', ' ', text)
        
        return text
    
    def _combine_text(
        self,
        headers: Dict[str, Any],
        body_text: str,
        email_data: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Combine headers and body into full text for embedding
        
        Args:
            headers: Email headers
            body_text: Email body text
            email_data: Additional email data
            
        Returns:
            Combined text
        """
        parts = []
        
        # Add subject
        if headers.get('subject'):
            parts.append(f"Subject: {headers['subject']}")
        
        # Add sender
        if headers.get('sender_email'):
            parts.append(f"From: {headers['sender_email']}")
        
        # Add recipients
        if headers.get('recipients'):
            parts.append(f"To: {', '.join(headers['recipients'])}")
        
        # Add CC
        if headers.get('cc'):
            parts.append(f"CC: {', '.join(headers['cc'])}")
        
        # Add date
        if headers.get('date'):
            parts.append(f"Date: {headers['date']}")
        
        # Add body
        if body_text:
            parts.append(f"\nBody:\n{body_text}")
        
        return '\n'.join(parts)
    
    async def extract_text_from_dict(self, email_data: Dict[str, Any]) -> str:
        """
        Extract text from email data dictionary (from API responses)
        
        Args:
            email_data: Email data dictionary
            
        Returns:
            Extracted text
        """
        parts = []
        
        # Add subject
        if email_data.get('subject'):
            parts.append(f"Subject: {email_data['subject']}")
        
        # Add sender
        if email_data.get('sender_email'):
            parts.append(f"From: {email_data['sender_email']}")
        
        # Add recipients
        if email_data.get('recipients'):
            if isinstance(email_data['recipients'], list):
                parts.append(f"To: {', '.join(email_data['recipients'])}")
            else:
                parts.append(f"To: {email_data['recipients']}")
        
        # Add body
        body = email_data.get('body', '')
        if body:
            # If body is HTML, convert to text
            if '<' in body and '>' in body:
                body = self._html_to_text(body)
            parts.append(f"\nBody:\n{body}")
        
        # Combine and clean
        text = '\n'.join(parts)
        return self._clean_text(text)
