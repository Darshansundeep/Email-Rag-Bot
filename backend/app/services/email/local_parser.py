"""Local email file parser for .eml and .msg files"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from email import message_from_binary_file, policy
from email.message import Message
import email
import os
import re

try:
    from msg_parser import MsgParser
    MSG_PARSER_AVAILABLE = True
except ImportError:
    MSG_PARSER_AVAILABLE = False
    logging.warning("msg-parser not installed. .msg file parsing will be disabled.")

from app.core.config import settings

logger = logging.getLogger(__name__)


class LocalEmailParser:
    """Parser for local email files (.eml and .msg)"""
    
    def __init__(self):
        self.storage_path = settings.LOCAL_STORAGE_PATH
        
    async def parse_eml_file(self, file_path: str) -> Dict[str, Any]:
        """
        Parse .eml (RFC 822) email file
        
        Args:
            file_path: Path to .eml file
            
        Returns:
            Dictionary containing email metadata and content
        """
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            with open(file_path, 'rb') as f:
                msg = message_from_binary_file(f, policy=policy.default)
            
            # Extract basic metadata
            subject = msg.get('subject', '')
            sender = msg.get('from', '')
            sender_email = self._extract_email_address(sender)
            
            # Parse recipients
            recipients = self._parse_email_addresses(msg.get('to', ''))
            cc = self._parse_email_addresses(msg.get('cc', ''))
            bcc = self._parse_email_addresses(msg.get('bcc', ''))
            
            # Parse dates
            date_str = msg.get('date', '')
            sent_date = self._parse_date(date_str)
            received_date = sent_date  # For local files, sent and received are the same
            
            # Extract body
            body = self._extract_body(msg)
            
            # Extract attachments
            attachments = self._extract_attachments(msg, file_path)
            has_attachments = len(attachments) > 0
            
            # Generate external ID from file path
            external_id = self._generate_external_id(file_path)
            
            # Get file size
            size_bytes = os.path.getsize(file_path)
            
            email_data = {
                "external_id": external_id,
                "subject": subject,
                "sender": sender,
                "sender_email": sender_email,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "sent_date": sent_date,
                "received_date": received_date,
                "folder": "local",
                "has_attachments": has_attachments,
                "attachment_count": len(attachments),
                "size_bytes": size_bytes,
                "body": body,
                "is_read": True,  # Local files are considered read
                "is_starred": False,
                "labels": ["local"],
                "thread_id": None,
                "attachments": attachments,
                "file_path": file_path
            }
            
            logger.info(f"Successfully parsed .eml file: {file_path}")
            return email_data
            
        except Exception as e:
            logger.error(f"Error parsing .eml file {file_path}: {str(e)}")
            raise
    
    async def parse_msg_file(self, file_path: str) -> Dict[str, Any]:
        """
        Parse .msg (Outlook) email file
        
        Args:
            file_path: Path to .msg file
            
        Returns:
            Dictionary containing email metadata and content
        """
        if not MSG_PARSER_AVAILABLE:
            raise ImportError(
                "msg-parser library is not installed. "
                "Install it with: pip install msg-parser"
            )
        
        try:
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            parser = MsgParser()
            msg = parser.parse_msg(file_path)
            
            # Extract basic metadata
            subject = msg.subject or ''
            sender = msg.sender or ''
            sender_email = self._extract_email_address(sender)
            
            # Parse recipients
            recipients = []
            if msg.to:
                recipients = self._parse_email_addresses(msg.to)
            
            cc = []
            if msg.cc:
                cc = self._parse_email_addresses(msg.cc)
            
            bcc = []
            if msg.bcc:
                bcc = self._parse_email_addresses(msg.bcc)
            
            # Parse dates
            sent_date = msg.date
            if isinstance(sent_date, datetime):
                received_date = sent_date
            else:
                sent_date = None
                received_date = None
            
            # Extract body
            body = ""
            if msg.body:
                body = msg.body
            elif msg.htmlBody:
                body = msg.htmlBody
            
            # Extract attachments
            attachments = self._extract_msg_attachments(msg, file_path)
            has_attachments = len(attachments) > 0
            
            # Generate external ID from file path
            external_id = self._generate_external_id(file_path)
            
            # Get file size
            size_bytes = os.path.getsize(file_path)
            
            email_data = {
                "external_id": external_id,
                "subject": subject,
                "sender": sender,
                "sender_email": sender_email,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "sent_date": sent_date,
                "received_date": received_date,
                "folder": "local",
                "has_attachments": has_attachments,
                "attachment_count": len(attachments),
                "size_bytes": size_bytes,
                "body": body,
                "is_read": True,
                "is_starred": False,
                "labels": ["local"],
                "thread_id": None,
                "attachments": attachments,
                "file_path": file_path
            }
            
            logger.info(f"Successfully parsed .msg file: {file_path}")
            return email_data
            
        except Exception as e:
            logger.error(f"Error parsing .msg file {file_path}: {str(e)}")
            raise
    
    def _extract_body(self, msg: Message) -> str:
        """
        Extract email body from message object
        
        Args:
            msg: Email message object
            
        Returns:
            Email body as string
        """
        body = ""
        
        if msg.is_multipart():
            # Multipart email - iterate through parts
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition", ""))
                
                # Skip attachments
                if "attachment" in content_disposition:
                    continue
                
                # Extract text/plain or text/html
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        try:
                            body += payload.decode('utf-8', errors='ignore') + "\n"
                        except UnicodeDecodeError:
                            body += payload.decode('latin-1', errors='ignore') + "\n"
                
                elif content_type == "text/html":
                    payload = part.get_payload(decode=True)
                    if payload:
                        try:
                            body += payload.decode('utf-8', errors='ignore') + "\n"
                        except UnicodeDecodeError:
                            body += payload.decode('latin-1', errors='ignore') + "\n"
        else:
            # Single part email
            payload = msg.get_payload(decode=True)
            if payload:
                try:
                    body = payload.decode('utf-8', errors='ignore')
                except UnicodeDecodeError:
                    body = payload.decode('latin-1', errors='ignore')
        
        return body.strip()
    
    def _extract_attachments(self, msg: Message, file_path: str) -> List[Dict[str, Any]]:
        """
        Extract attachment metadata from email message
        
        Args:
            msg: Email message object
            file_path: Path to email file
            
        Returns:
            List of attachment metadata
        """
        attachments = []
        
        for part in msg.walk():
            content_disposition = str(part.get("Content-Disposition", ""))
            
            if "attachment" in content_disposition:
                filename = part.get_filename()
                if filename:
                    content_type = part.get_content_type()
                    size = len(part.get_payload(decode=True) or b'')
                    
                    attachments.append({
                        'filename': filename,
                        'content_type': content_type,
                        'size': size,
                        'file_path': file_path,
                        'part_index': len(attachments)
                    })
        
        return attachments
    
    def _extract_msg_attachments(self, msg, file_path: str) -> List[Dict[str, Any]]:
        """
        Extract attachment metadata from .msg file
        
        Args:
            msg: Parsed msg object
            file_path: Path to email file
            
        Returns:
            List of attachment metadata
        """
        attachments = []
        
        if hasattr(msg, 'attachments') and msg.attachments:
            for i, attachment in enumerate(msg.attachments):
                filename = getattr(attachment, 'name', f'attachment_{i}')
                content_type = getattr(attachment, 'contentType', 'application/octet-stream')
                size = getattr(attachment, 'size', 0)
                
                attachments.append({
                    'filename': filename,
                    'content_type': content_type,
                    'size': size,
                    'file_path': file_path,
                    'attachment_index': i
                })
        
        return attachments
    
    def _extract_email_address(self, address_string: str) -> str:
        """
        Extract email address from address string
        
        Args:
            address_string: Address string (e.g., "John Doe <john@example.com>")
            
        Returns:
            Email address only
        """
        if not address_string:
            return ""
        
        # Use regex to extract email address
        match = re.search(r'<([^>]+)>', address_string)
        if match:
            return match.group(1)
        
        # If no angle brackets, check if it's a plain email
        if '@' in address_string:
            return address_string.strip()
        
        return ""
    
    def _parse_email_addresses(self, address_string: str) -> List[str]:
        """
        Parse multiple email addresses from address string
        
        Args:
            address_string: Comma-separated address string
            
        Returns:
            List of email addresses
        """
        if not address_string:
            return []
        
        addresses = []
        parts = address_string.split(',')
        
        for part in parts:
            email = self._extract_email_address(part.strip())
            if email:
                addresses.append(email)
        
        return addresses
    
    def _parse_date(self, date_string: str) -> Optional[datetime]:
        """
        Parse email date string to datetime object
        
        Args:
            date_string: Date string from email header
            
        Returns:
            Datetime object or None if parsing fails
        """
        if not date_string:
            return None
        
        try:
            # Try parsing with email.utils.parsedate_to_datetime
            parsed_date = email.utils.parsedate_to_datetime(date_string)
            return parsed_date
        except Exception as e:
            logger.warning(f"Failed to parse date '{date_string}': {str(e)}")
            return None
    
    def _generate_external_id(self, file_path: str) -> str:
        """
        Generate external ID from file path
        
        Args:
            file_path: Path to email file
            
        Returns:
            Unique external ID
        """
        # Use file path hash as external ID
        import hashlib
        abs_path = os.path.abspath(file_path)
        return hashlib.md5(abs_path.encode()).hexdigest()
    
    async def scan_local_directory(
        self,
        directory_path: str,
        recursive: bool = True
    ) -> List[str]:
        """
        Scan directory for email files (.eml and .msg)
        
        Args:
            directory_path: Path to directory to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of file paths
        """
        email_files = []
        
        if not os.path.exists(directory_path):
            logger.warning(f"Directory not found: {directory_path}")
            return email_files
        
        try:
            if recursive:
                for root, dirs, files in os.walk(directory_path):
                    for file in files:
                        if file.lower().endswith(('.eml', '.msg')):
                            file_path = os.path.join(root, file)
                            email_files.append(file_path)
            else:
                for file in os.listdir(directory_path):
                    if file.lower().endswith(('.eml', '.msg')):
                        file_path = os.path.join(directory_path, file)
                        email_files.append(file_path)
            
            logger.info(f"Found {len(email_files)} email files in {directory_path}")
            return email_files
            
        except Exception as e:
            logger.error(f"Error scanning directory {directory_path}: {str(e)}")
            raise
    
    async def get_file_modification_time(self, file_path: str) -> Optional[datetime]:
        """
        Get file modification time
        
        Args:
            file_path: Path to file
            
        Returns:
            Datetime of last modification or None
        """
        try:
            if not os.path.exists(file_path):
                return None
            
            mod_time = os.path.getmtime(file_path)
            return datetime.fromtimestamp(mod_time)
        except Exception as e:
            logger.error(f"Error getting modification time for {file_path}: {str(e)}")
            return None
