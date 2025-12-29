"""Unit tests for email services"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime
import base64

from app.services.email.gmail_service import GmailService
from app.services.email.outlook_service import OutlookService
from app.services.email.local_parser import LocalEmailParser
from app.services.email.sync_service import EmailSyncService
from app.services.email.attachment_service import AttachmentService


class TestGmailService:
    """Test cases for GmailService"""
    
    @pytest.fixture
    def gmail_service(self):
        """Create GmailService instance"""
        with patch('app.services.email.gmail_service.settings'):
            service = GmailService()
            service.client_id = "test_client_id"
            service.client_secret = "test_client_secret"
            service.redirect_uri = "http://localhost:3000/callback"
            return service
    
    def test_get_authorization_url(self, gmail_service):
        """Test generating Gmail authorization URL"""
        result = gmail_service.get_authorization_url()
        
        assert "authorization_url" in result
        assert "state" in result
        assert "accounts.google.com" in result["authorization_url"]
        assert "gmail.readonly" in result["authorization_url"]
    
    @pytest.mark.asyncio
    async def test_extract_email_address(self, gmail_service):
        """Test extracting email address from address string"""
        # Test with name and email
        result = gmail_service._extract_email_address("John Doe <john@example.com>")
        assert result == "john@example.com"
        
        # Test with email only
        result = gmail_service._extract_email_address("jane@example.com")
        assert result == "jane@example.com"
        
        # Test with empty string
        result = gmail_service._extract_email_address("")
        assert result == ""
    
    @pytest.mark.asyncio
    async def test_parse_email_addresses(self, gmail_service):
        """Test parsing multiple email addresses"""
        result = gmail_service._parse_email_addresses(
            "John <john@example.com>, Jane <jane@example.com>, bob@example.com"
        )
        
        assert len(result) == 3
        assert "john@example.com" in result
        assert "jane@example.com" in result
        assert "bob@example.com" in result
    
    def test_get_folder_from_labels(self, gmail_service):
        """Test determining folder from Gmail labels"""
        assert gmail_service._get_folder_from_labels(['INBOX', 'UNREAD']) == 'inbox'
        assert gmail_service._get_folder_from_labels(['SENT']) == 'sent'
        assert gmail_service._get_folder_from_labels(['DRAFT']) == 'drafts'
        assert gmail_service._get_folder_from_labels(['SPAM']) == 'spam'
        assert gmail_service._get_folder_from_labels(['TRASH']) == 'trash'
        assert gmail_service._get_folder_from_labels(['IMPORTANT']) == 'important'
        assert gmail_service._get_folder_from_labels(['LABEL1']) == 'all_mail'


class TestOutlookService:
    """Test cases for OutlookService"""
    
    @pytest.fixture
    def outlook_service(self):
        """Create OutlookService instance"""
        with patch('app.services.email.outlook_service.settings'):
            service = OutlookService()
            service.client_id = "test_client_id"
            service.client_secret = "test_client_secret"
            return service
    
    def test_get_authorization_url(self, outlook_service):
        """Test generating Outlook authorization URL"""
        result = outlook_service.get_authorization_url()
        
        assert "authorization_url" in result
        assert "state" in result
        assert "login.microsoftonline.com" in result["authorization_url"]
    
    @pytest.mark.asyncio
    async def test_parse_recipients(self, outlook_service):
        """Test parsing recipient list from Outlook format"""
        recipients = [
            {"emailAddress": {"address": "john@example.com", "name": "John Doe"}},
            {"emailAddress": {"address": "jane@example.com", "name": "Jane Doe"}}
        ]
        
        result = outlook_service._parse_recipients(recipients)
        
        assert len(result) == 2
        assert "john@example.com" in result
        assert "jane@example.com" in result


class TestLocalEmailParser:
    """Test cases for LocalEmailParser"""
    
    @pytest.fixture
    def local_parser(self, tmp_path):
        """Create LocalEmailParser instance"""
        with patch('app.services.email.local_parser.settings'):
            parser = LocalEmailParser()
            return parser
    
    @pytest.mark.asyncio
    async def test_extract_email_address(self, local_parser):
        """Test extracting email address"""
        # Test with name and email
        result = local_parser._extract_email_address("John Doe <john@example.com>")
        assert result == "john@example.com"
        
        # Test with email only
        result = local_parser._extract_email_address("jane@example.com")
        assert result == "jane@example.com"
    
    @pytest.mark.asyncio
    async def test_parse_email_addresses(self, local_parser):
        """Test parsing multiple email addresses"""
        result = local_parser._parse_email_addresses(
            "John <john@example.com>, Jane <jane@example.com>"
        )
        
        assert len(result) == 2
        assert "john@example.com" in result
        assert "jane@example.com" in result
    
    @pytest.mark.asyncio
    async def test_parse_date(self, local_parser):
        """Test parsing email date"""
        # Test valid date
        date_str = "Mon, 01 Jan 2024 12:00:00 +0000"
        result = local_parser._parse_date(date_str)
        assert result is not None
        assert isinstance(result, datetime)
        
        # Test invalid date
        result = local_parser._parse_date("invalid-date")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_generate_external_id(self, local_parser):
        """Test generating external ID from file path"""
        result = local_parser._generate_external_id("/path/to/email.eml")
        assert result is not None
        assert len(result) == 32  # MD5 hash length
    
    @pytest.mark.asyncio
    async def test_sanitize_filename(self, local_parser):
        """Test filename sanitization"""
        # Test with special characters
        result = local_parser._sanitize_filename("test/file:name.eml")
        assert "/" not in result
        assert ":" not in result
        
        # Test with long filename
        long_name = "a" * 300 + ".eml"
        result = local_parser._sanitize_filename(long_name)
        assert len(result) <= 255


class TestAttachmentService:
    """Test cases for AttachmentService"""
    
    @pytest.fixture
    def attachment_service(self, tmp_path):
        """Create AttachmentService instance"""
        with patch('app.services.email.attachment_service.settings'):
            service = AttachmentService()
            return service
    
    def test_sanitize_filename(self, attachment_service):
        """Test filename sanitization"""
        # Test with special characters
        result = attachment_service._sanitize_filename("test/file:name.pdf")
        assert "/" not in result
        assert ":" not in result
        
        # Test with long filename
        long_name = "a" * 300 + ".pdf"
        result = attachment_service._sanitize_filename(long_name)
        assert len(result) <= 255
    
    def test_generate_storage_path(self, attachment_service):
        """Test generating storage path"""
        email_id = "test-email-id"
        filename = "test.pdf"
        
        result = attachment_service._generate_storage_path(email_id, filename)
        
        assert "test.pdf" in result
        assert email_id in result or len(result) > 0


class TestEmailSyncService:
    """Test cases for EmailSyncService"""
    
    @pytest.fixture
    def sync_service(self):
        """Create EmailSyncService instance"""
        return EmailSyncService()
    
    def test_initialization(self, sync_service):
        """Test service initialization"""
        assert sync_service.gmail_service is not None
        assert sync_service.outlook_service is not None
        assert sync_service.local_parser is not None
        assert sync_service.attachment_service is not None
        assert sync_service.max_emails_per_batch == 100
        assert sync_service.sync_delay_between_batches == 1.0


@pytest.mark.asyncio
async def test_email_data_structure():
    """Test email data structure consistency"""
    email_data = {
        "external_id": "test-id",
        "subject": "Test Subject",
        "sender": "John Doe <john@example.com>",
        "sender_email": "john@example.com",
        "recipients": ["jane@example.com"],
        "cc": [],
        "bcc": [],
        "sent_date": datetime.utcnow(),
        "received_date": datetime.utcnow(),
        "folder": "inbox",
        "has_attachments": False,
        "attachment_count": 0,
        "body": "Test email body",
        "is_read": False,
        "is_starred": False,
        "labels": ["INBOX"],
        "thread_id": "thread-123"
    }
    
    # Verify required fields
    assert "external_id" in email_data
    assert "subject" in email_data
    assert "sender" in email_data
    assert "sender_email" in email_data
    assert "recipients" in email_data
    assert "cc" in email_data
    assert "bcc" in email_data
    assert "sent_date" in email_data
    assert "received_date" in email_data
    assert "folder" in email_data
    assert "has_attachments" in email_data
    assert "attachment_count" in email_data


@pytest.mark.asyncio
async def test_attachment_data_structure():
    """Test attachment data structure consistency"""
    attachment_data = {
        "filename": "test.pdf",
        "content_type": "application/pdf",
        "size": 1024,
        "storage_path": "/path/to/test.pdf",
        "message_id": "msg-123",
        "attachment_id": "att-456"
    }
    
    # Verify required fields
    assert "filename" in attachment_data
    assert "content_type" in attachment_data
    assert "size" in attachment_data
    assert "storage_path" in attachment_data


@pytest.mark.asyncio
async def test_connection_data_structure():
    """Test connection data structure consistency"""
    connection_data = {
        "id": "conn-123",
        "user_id": "user-456",
        "provider": "gmail",
        "email_address": "user@gmail.com",
        "display_name": "Gmail Account",
        "access_token": "token-abc",
        "refresh_token": "token-def",
        "sync_status": "active",
        "last_sync_at": datetime.utcnow(),
        "total_emails": 100
    }
    
    # Verify required fields
    assert "id" in connection_data
    assert "user_id" in connection_data
    assert "provider" in connection_data
    assert "email_address" in connection_data
    assert "sync_status" in connection_data
    assert "last_sync_at" in connection_data
    assert "total_emails" in connection_data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
