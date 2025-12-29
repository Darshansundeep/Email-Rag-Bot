"""Integration tests for database operations"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import get_db
from app.models.user import User
from app.models.email import Email
from app.models.email_connection import EmailConnection
from app.models.attachment import Attachment
from app.models.query_history import QueryHistory
from app.models.report import Report
from app.models.llm_configuration import LLMConfiguration


@pytest.fixture
def test_db_engine():
    """Create test database engine"""
    # Use SQLite in-memory database for testing
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False}
    )
    return engine


@pytest.fixture
def test_db_session(test_db_engine):
    """Create test database session"""
    from app.models import Base
    Base.metadata.create_all(bind=test_db_engine)
    
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_db_engine
    )
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


class TestUserOperations:
    """Tests for user database operations"""
    
    def test_create_user(self, test_db_session):
        """Test creating a user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        
        test_db_session.add(user)
        test_db_session.commit()
        test_db_session.refresh(user)
        
        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.username == "testuser"
    
    def test_get_user_by_email(self, test_db_session):
        """Test retrieving user by email"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        
        test_db_session.add(user)
        test_db_session.commit()
        
        retrieved = test_db_session.query(User).filter(
            User.email == "test@example.com"
        ).first()
        
        assert retrieved is not None
        assert retrieved.id == user.id
    
    def test_update_user(self, test_db_session):
        """Test updating user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        
        test_db_session.add(user)
        test_db_session.commit()
        
        # Update user
        user.username = "updateduser"
        test_db_session.commit()
        test_db_session.refresh(user)
        
        assert user.username == "updateduser"
    
    def test_delete_user(self, test_db_session):
        """Test deleting user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        
        test_db_session.add(user)
        test_db_session.commit()
        user_id = user.id
        
        # Delete user
        test_db_session.delete(user)
        test_db_session.commit()
        
        # Verify deletion
        retrieved = test_db_session.query(User).filter(
            User.id == user_id
        ).first()
        
        assert retrieved is None


class TestEmailConnectionOperations:
    """Tests for email connection database operations"""
    
    def test_create_email_connection(self, test_db_session):
        """Test creating email connection"""
        # Create user first
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        # Create connection
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            display_name="Test Gmail",
            access_token="access_token_123",
            refresh_token="refresh_token_123",
            sync_status="active",
            last_sync_at=datetime.utcnow()
        )
        
        test_db_session.add(connection)
        test_db_session.commit()
        test_db_session.refresh(connection)
        
        assert connection.id is not None
        assert connection.provider == "gmail"
        assert connection.sync_status == "active"
    
    def test_get_connections_by_user(self, test_db_session):
        """Test getting connections for a user"""
        # Create user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        # Create multiple connections
        for i in range(3):
            connection = EmailConnection(
                user_id=user.id,
                provider="gmail" if i < 2 else "outlook",
                email_address=f"test{i}@example.com",
                display_name=f"Connection {i}",
                sync_status="active"
            )
            test_db_session.add(connection)
        
        test_db_session.commit()
        
        # Retrieve connections
        connections = test_db_session.query(EmailConnection).filter(
            EmailConnection.user_id == user.id
        ).all()
        
        assert len(connections) == 3
    
    def test_update_sync_status(self, test_db_session):
        """Test updating sync status"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        # Update sync status
        connection.sync_status = "syncing"
        connection.last_sync_at = datetime.utcnow()
        test_db_session.commit()
        test_db_session.refresh(connection)
        
        assert connection.sync_status == "syncing"


class TestEmailOperations:
    """Tests for email database operations"""
    
    def test_create_email(self, test_db_session):
        """Test creating email"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        email = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-123",
            subject="Test Email",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["jane@example.com"],
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
            sent_date=datetime.utcnow(),
            received_date=datetime.utcnow(),
            folder="inbox",
            has_attachments=True,
            attachment_count=2,
            body="Test email body",
            is_read=False,
            is_starred=False,
            labels=["INBOX", "UNREAD"],
            thread_id="thread-123"
        )
        
        test_db_session.add(email)
        test_db_session.commit()
        test_db_session.refresh(email)
        
        assert email.id is not None
        assert email.subject == "Test Email"
        assert email.has_attachments is True
    
    def test_get_emails_by_user(self, test_db_session):
        """Test getting emails for a user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        # Create multiple emails
        for i in range(5):
            email = Email(
                user_id=user.id,
                connection_id=connection.id,
                external_id=f"ext-{i}",
                subject=f"Email {i}",
                sender=f"Sender {i}",
                sender_email=f"sender{i}@example.com",
                recipients=["recipient@example.com"],
                received_date=datetime.utcnow() - timedelta(days=i),
                folder="inbox",
                body=f"Body {i}"
            )
            test_db_session.add(email)
        
        test_db_session.commit()
        
        # Retrieve emails
        emails = test_db_session.query(Email).filter(
            Email.user_id == user.id
        ).order_by(Email.received_date.desc()).all()
        
        assert len(emails) == 5
    
    def test_search_emails(self, test_db_session):
        """Test searching emails"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        # Create emails with different subjects
        email1 = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-1",
            subject="Budget Report",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            body="This is about the budget"
        )
        
        email2 = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-2",
            subject="Meeting Schedule",
            sender="Jane Doe",
            sender_email="jane@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            body="Meeting details"
        )
        
        test_db_session.add(email1)
        test_db_session.add(email2)
        test_db_session.commit()
        
        # Search for "budget"
        results = test_db_session.query(Email).filter(
            Email.user_id == user.id,
            Email.subject.ilike("%budget%")
        ).all()
        
        assert len(results) == 1
        assert results[0].subject == "Budget Report"


class TestAttachmentOperations:
    """Tests for attachment database operations"""
    
    def test_create_attachment(self, test_db_session):
        """Test creating attachment"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        email = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-1",
            subject="Test Email",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            has_attachments=True,
            attachment_count=1,
            body="Test body"
        )
        test_db_session.add(email)
        test_db_session.commit()
        
        attachment = Attachment(
            email_id=email.id,
            filename="test.pdf",
            content_type="application/pdf",
            size=1024,
            storage_path="/path/to/test.pdf",
            message_id="msg-123",
            attachment_id="att-456"
        )
        
        test_db_session.add(attachment)
        test_db_session.commit()
        test_db_session.refresh(attachment)
        
        assert attachment.id is not None
        assert attachment.filename == "test.pdf"
    
    def test_get_attachments_by_email(self, test_db_session):
        """Test getting attachments for an email"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        email = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-1",
            subject="Test Email",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            has_attachments=True,
            attachment_count=3,
            body="Test body"
        )
        test_db_session.add(email)
        test_db_session.commit()
        
        # Create multiple attachments
        for i in range(3):
            attachment = Attachment(
                email_id=email.id,
                filename=f"file{i}.pdf",
                content_type="application/pdf",
                size=1024 * (i + 1),
                storage_path=f"/path/to/file{i}.pdf"
            )
            test_db_session.add(attachment)
        
        test_db_session.commit()
        
        # Retrieve attachments
        attachments = test_db_session.query(Attachment).filter(
            Attachment.email_id == email.id
        ).all()
        
        assert len(attachments) == 3


class TestQueryHistoryOperations:
    """Tests for query history database operations"""
    
    def test_create_query_history(self, test_db_session):
        """Test creating query history entry"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        query_history = QueryHistory(
            user_id=user.id,
            query_text="Find emails about budget",
            query_type="search",
            result_count=5,
            processing_time_ms=500,
            tokens_used=100,
            cost=0.001,
            success=True
        )
        
        test_db_session.add(query_history)
        test_db_session.commit()
        test_db_session.refresh(query_history)
        
        assert query_history.id is not None
        assert query_history.query_text == "Find emails about budget"
        assert query_history.success is True
    
    def test_get_query_history_by_user(self, test_db_session):
        """Test getting query history for a user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        # Create multiple query history entries
        for i in range(5):
            query_history = QueryHistory(
                user_id=user.id,
                query_text=f"Query {i}",
                query_type="search",
                result_count=i + 1,
                processing_time_ms=100 * (i + 1),
                success=True
            )
            test_db_session.add(query_history)
        
        test_db_session.commit()
        
        # Retrieve query history
        history = test_db_session.query(QueryHistory).filter(
            QueryHistory.user_id == user.id
        ).order_by(QueryHistory.created_at.desc()).all()
        
        assert len(history) == 5


class TestReportOperations:
    """Tests for report database operations"""
    
    def test_create_report(self, test_db_session):
        """Test creating report"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        report = Report(
            user_id=user.id,
            report_type="excel",
            title="Test Report",
            file_path="/path/to/report.xlsx",
            status="completed",
            parameters={"date_range": {"start": "2024-01-01", "end": "2024-12-31"}},
            metadata={"email_count": 100}
        )
        
        test_db_session.add(report)
        test_db_session.commit()
        test_db_session.refresh(report)
        
        assert report.id is not None
        assert report.report_type == "excel"
        assert report.status == "completed"
    
    def test_get_reports_by_user(self, test_db_session):
        """Test getting reports for a user"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        # Create multiple reports
        for i in range(3):
            report = Report(
                user_id=user.id,
                report_type="excel" if i < 2 else "pdf",
                title=f"Report {i}",
                file_path=f"/path/to/report{i}.xlsx",
                status="completed"
            )
            test_db_session.add(report)
        
        test_db_session.commit()
        
        # Retrieve reports
        reports = test_db_session.query(Report).filter(
            Report.user_id == user.id
        ).all()
        
        assert len(reports) == 3


class TestLLMConfigurationOperations:
    """Tests for LLM configuration database operations"""
    
    def test_create_llm_configuration(self, test_db_session):
        """Test creating LLM configuration"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        config = LLMConfiguration(
            user_id=user.id,
            provider="openai",
            model="gpt-4o-mini",
            api_key="sk-test-key",
            is_default=True,
            is_active=True
        )
        
        test_db_session.add(config)
        test_db_session.commit()
        test_db_session.refresh(config)
        
        assert config.id is not None
        assert config.provider == "openai"
        assert config.model == "gpt-4o-mini"
    
    def test_get_default_configuration(self, test_db_session):
        """Test getting default LLM configuration"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        # Create default configuration
        config = LLMConfiguration(
            user_id=user.id,
            provider="openai",
            model="gpt-4o-mini",
            api_key="sk-test-key",
            is_default=True,
            is_active=True
        )
        test_db_session.add(config)
        test_db_session.commit()
        
        # Retrieve default configuration
        default_config = test_db_session.query(LLMConfiguration).filter(
            LLMConfiguration.user_id == user.id,
            LLMConfiguration.is_default == True
        ).first()
        
        assert default_config is not None
        assert default_config.is_default is True


class TestRelationships:
    """Tests for database relationships"""
    
    def test_user_email_relationships(self, test_db_session):
        """Test user-email relationships"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        email = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-1",
            subject="Test Email",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            body="Test body"
        )
        test_db_session.add(email)
        test_db_session.commit()
        
        # Test relationship
        retrieved_user = test_db_session.query(User).filter(
            User.id == user.id
        ).first()
        
        assert len(retrieved_user.email_connections) == 1
        assert len(retrieved_user.emails) == 1
    
    def test_email_attachment_relationship(self, test_db_session):
        """Test email-attachment relationship"""
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed_password_123"
        )
        test_db_session.add(user)
        test_db_session.commit()
        
        connection = EmailConnection(
            user_id=user.id,
            provider="gmail",
            email_address="test@gmail.com",
            sync_status="active"
        )
        test_db_session.add(connection)
        test_db_session.commit()
        
        email = Email(
            user_id=user.id,
            connection_id=connection.id,
            external_id="ext-1",
            subject="Test Email",
            sender="John Doe",
            sender_email="john@example.com",
            recipients=["recipient@example.com"],
            received_date=datetime.utcnow(),
            folder="inbox",
            has_attachments=True,
            attachment_count=2,
            body="Test body"
        )
        test_db_session.add(email)
        test_db_session.commit()
        
        # Create attachments
        for i in range(2):
            attachment = Attachment(
                email_id=email.id,
                filename=f"file{i}.pdf",
                content_type="application/pdf",
                size=1024,
                storage_path=f"/path/to/file{i}.pdf"
            )
            test_db_session.add(attachment)
        
        test_db_session.commit()
        
        # Test relationship
        retrieved_email = test_db_session.query(Email).filter(
            Email.id == email.id
        ).first()
        
        assert len(retrieved_email.attachments) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
