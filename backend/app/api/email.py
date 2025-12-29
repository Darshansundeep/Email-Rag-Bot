"""Email API endpoints for email integration"""
import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.models.email_connection import EmailConnection
from app.models.email import Email
from app.services.email.gmail_service import GmailService
from app.services.email.outlook_service import OutlookService
from app.services.email.local_parser import LocalEmailParser
from app.services.email.sync_service import EmailSyncService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/email", tags=["email"])


# Pydantic Models
class GmailConnectRequest(BaseModel):
    """Request model for Gmail connection"""
    redirect_uri: Optional[str] = None


class OutlookConnectRequest(BaseModel):
    """Request model for Outlook connection"""
    redirect_uri: Optional[str] = None


class LocalConnectRequest(BaseModel):
    """Request model for local email connection"""
    directory_path: str
    display_name: str


class OAuthCallbackRequest(BaseModel):
    """Request model for OAuth callback"""
    code: str
    state: Optional[str] = None


class AuthorizationUrlResponse(BaseModel):
    """Response model for authorization URL"""
    authorization_url: str
    state: str


class TokenExchangeResponse(BaseModel):
    """Response model for token exchange"""
    access_token: str
    refresh_token: str
    expires_at: datetime


class ConnectionResponse(BaseModel):
    """Response model for email connection"""
    id: str
    user_id: str
    provider: str
    email_address: str
    display_name: Optional[str]
    sync_status: str
    last_sync_at: Optional[datetime]
    total_emails: int
    created_at: datetime


class SyncRequest(BaseModel):
    """Request model for email sync"""
    connection_id: str
    force_full_sync: bool = False


class SyncResponse(BaseModel):
    """Response model for email sync"""
    connection_id: str
    emails_processed: int
    emails_added: int
    emails_updated: int
    errors: List[str]
    total_emails: int


class EmailResponse(BaseModel):
    """Response model for email"""
    id: str
    connection_id: str
    external_id: str
    subject: str
    sender: str
    sender_email: str
    recipients: List[str]
    cc: List[str]
    bcc: List[str]
    sent_date: Optional[datetime]
    received_date: Optional[datetime]
    folder: str
    has_attachments: bool
    attachment_count: int
    is_read: bool
    is_starred: bool
    labels: List[str]
    created_at: datetime


# Helper Functions
async def get_current_user_mock() -> User:
    """Mock function to get current user (replace with actual auth)"""
    # TODO: Replace with actual authentication
    return User(id="mock-user-id", email="user@example.com")


# Endpoints

@router.post("/connect/gmail", response_model=AuthorizationUrlResponse)
async def connect_gmail(
    request: GmailConnectRequest,
    current_user: User = Depends(get_current_user_mock)
):
    """
    Initiate Gmail OAuth connection
    
    Returns authorization URL for user to grant access
    """
    try:
        gmail_service = GmailService()
        
        # Use provided redirect URI or default
        redirect_uri = request.redirect_uri or gmail_service.redirect_uri
        
        # Generate authorization URL
        result = gmail_service.get_authorization_url()
        
        return AuthorizationUrlResponse(
            authorization_url=result["authorization_url"],
            state=result["state"]
        )
    except Exception as e:
        logger.error(f"Error initiating Gmail connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate Gmail connection: {str(e)}"
        )


@router.post("/connect/outlook", response_model=AuthorizationUrlResponse)
async def connect_outlook(
    request: OutlookConnectRequest,
    current_user: User = Depends(get_current_user_mock)
):
    """
    Initiate Outlook OAuth connection
    
    Returns authorization URL for user to grant access
    """
    try:
        outlook_service = OutlookService()
        
        # Generate authorization URL
        result = outlook_service.get_authorization_url()
        
        return AuthorizationUrlResponse(
            authorization_url=result["authorization_url"],
            state=result["state"]
        )
    except Exception as e:
        logger.error(f"Error initiating Outlook connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to initiate Outlook connection: {str(e)}"
        )


@router.post("/connect/local")
async def connect_local(
    request: LocalConnectRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Connect local email directory
    
    Creates a connection for scanning local email files
    """
    try:
        # Create connection record
        connection = EmailConnection(
            user_id=current_user.id,
            provider="local",
            email_address=request.directory_path,  # Using directory path as email_address
            display_name=request.display_name,
            sync_status="active"
        )
        
        db.add(connection)
        await db.commit()
        await db.refresh(connection)
        
        logger.info(f"Created local connection: {connection.id}")
        return {"connection_id": str(connection.id)}
    except Exception as e:
        logger.error(f"Error creating local connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create local connection: {str(e)}"
        )


@router.post("/callback/gmail")
async def gmail_callback(
    request: OAuthCallbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Handle Gmail OAuth callback
    
    Exchanges authorization code for tokens and creates connection
    """
    try:
        gmail_service = GmailService()
        
        # Exchange code for tokens
        token_data = await gmail_service.exchange_code_for_tokens(request.code)
        
        # Get user profile
        service = gmail_service.get_gmail_service(token_data["access_token"])
        profile = await gmail_service.get_profile(service)
        
        # Create connection record
        connection = EmailConnection(
            user_id=current_user.id,
            provider="gmail",
            email_address=profile["email_address"],
            display_name=profile["email_address"],
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            token_expires_at=datetime.fromtimestamp(token_data["expires_in"]),
            sync_status="active"
        )
        
        db.add(connection)
        await db.commit()
        await db.refresh(connection)
        
        logger.info(f"Created Gmail connection: {connection.id}")
        return {"connection_id": str(connection.id)}
    except Exception as e:
        logger.error(f"Error handling Gmail callback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete Gmail connection: {str(e)}"
        )


@router.post("/callback/outlook")
async def outlook_callback(
    request: OAuthCallbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Handle Outlook OAuth callback
    
    Exchanges authorization code for tokens and creates connection
    """
    try:
        outlook_service = OutlookService()
        
        # Exchange code for tokens
        token_data = await outlook_service.exchange_code_for_tokens(request.code)
        
        # Get user profile
        profile = await outlook_service.get_profile(token_data["access_token"])
        
        # Create connection record
        connection = EmailConnection(
            user_id=current_user.id,
            provider="outlook",
            email_address=profile["email_address"],
            display_name=profile.get("display_name", profile["email_address"]),
            access_token=token_data["access_token"],
            refresh_token=token_data["refresh_token"],
            token_expires_at=datetime.fromtimestamp(token_data["expires_in"]),
            sync_status="active"
        )
        
        db.add(connection)
        await db.commit()
        await db.refresh(connection)
        
        logger.info(f"Created Outlook connection: {connection.id}")
        return {"connection_id": str(connection.id)}
    except Exception as e:
        logger.error(f"Error handling Outlook callback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to complete Outlook connection: {str(e)}"
        )


@router.post("/sync", response_model=SyncResponse)
async def sync_emails(
    request: SyncRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Sync emails from a connection
    
    Triggers email synchronization for specified connection
    """
    try:
        # Verify connection belongs to user
        from sqlalchemy import select
        result = await db.execute(
            select(EmailConnection).where(
                EmailConnection.id == request.connection_id,
                EmailConnection.user_id == current_user.id
            )
        )
        connection = result.scalar_one_or_none()
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        # Sync emails
        sync_service = EmailSyncService()
        sync_result = await sync_service.sync_connection(
            db, request.connection_id, request.force_full_sync
        )
        
        return SyncResponse(
            connection_id=request.connection_id,
            emails_processed=sync_result.get("emails_processed", 0),
            emails_added=sync_result.get("emails_added", 0),
            emails_updated=sync_result.get("emails_updated", 0),
            errors=sync_result.get("errors", []),
            total_emails=sync_result.get("total_emails", 0)
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing emails: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync emails: {str(e)}"
        )


@router.post("/sync/all")
async def sync_all_emails(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Sync all email connections for user
    
    Triggers synchronization for all active connections
    """
    try:
        sync_service = EmailSyncService()
        sync_result = await sync_service.sync_all_connections(db, current_user.id)
        
        return {
            "connections_synced": sync_result.get("connections_synced", 0),
            "total_emails_processed": sync_result.get("total_emails_processed", 0),
            "total_emails_added": sync_result.get("total_emails_added", 0),
            "total_emails_updated": sync_result.get("total_emails_updated", 0),
            "total_errors": sync_result.get("total_errors", []),
            "connection_results": sync_result.get("connection_results", [])
        }
    except Exception as e:
        logger.error(f"Error syncing all emails: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to sync emails: {str(e)}"
        )


@router.get("/connections", response_model=List[ConnectionResponse])
async def list_connections(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    List all email connections for user
    """
    try:
        from sqlalchemy import select
        result = await db.execute(
            select(EmailConnection).where(
                EmailConnection.user_id == current_user.id
            )
        )
        connections = result.scalars().all()
        
        return [
            ConnectionResponse(
                id=str(conn.id),
                user_id=str(conn.user_id),
                provider=conn.provider,
                email_address=conn.email_address,
                display_name=conn.display_name,
                sync_status=conn.sync_status,
                last_sync_at=conn.last_sync_at,
                total_emails=conn.total_emails,
                created_at=conn.created_at
            )
            for conn in connections
        ]
    except Exception as e:
        logger.error(f"Error listing connections: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list connections: {str(e)}"
        )


@router.get("/connections/{connection_id}", response_model=ConnectionResponse)
async def get_connection(
    connection_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Get details of a specific email connection
    """
    try:
        from sqlalchemy import select
        result = await db.execute(
            select(EmailConnection).where(
                EmailConnection.id == connection_id,
                EmailConnection.user_id == current_user.id
            )
        )
        connection = result.scalar_one_or_none()
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        return ConnectionResponse(
            id=str(connection.id),
            user_id=str(connection.user_id),
            provider=connection.provider,
            email_address=connection.email_address,
            display_name=connection.display_name,
            sync_status=connection.sync_status,
            last_sync_at=connection.last_sync_at,
            total_emails=connection.total_emails,
            created_at=connection.created_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connection: {str(e)}"
        )


@router.delete("/connections/{connection_id}")
async def delete_connection(
    connection_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Delete an email connection
    """
    try:
        from sqlalchemy import select
        result = await db.execute(
            select(EmailConnection).where(
                EmailConnection.id == connection_id,
                EmailConnection.user_id == current_user.id
            )
        )
        connection = result.scalar_one_or_none()
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connection not found"
            )
        
        await db.delete(connection)
        await db.commit()
        
        logger.info(f"Deleted connection: {connection_id}")
        return {"message": "Connection deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete connection: {str(e)}"
        )


@router.get("/emails", response_model=List[EmailResponse])
async def list_emails(
    connection_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    List synced emails with pagination
    """
    try:
        from sqlalchemy import select, and_
        
        query = select(Email).where(Email.user_id == current_user.id)
        
        if connection_id:
            query = query.where(Email.connection_id == connection_id)
        
        query = query.order_by(Email.received_date.desc())
        query = query.limit(limit).offset(offset)
        
        result = await db.execute(query)
        emails = result.scalars().all()
        
        return [
            EmailResponse(
                id=str(email.id),
                connection_id=str(email.connection_id),
                external_id=email.external_id,
                subject=email.subject,
                sender=email.sender,
                sender_email=email.sender_email,
                recipients=email.recipients or [],
                cc=email.cc or [],
                bcc=email.bcc or [],
                sent_date=email.sent_date,
                received_date=email.received_date,
                folder=email.folder,
                has_attachments=email.has_attachments,
                attachment_count=email.attachment_count,
                is_read=email.is_read,
                is_starred=email.is_starred,
                labels=email.labels or [],
                created_at=email.created_at
            )
            for email in emails
        ]
    except Exception as e:
        logger.error(f"Error listing emails: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list emails: {str(e)}"
        )


@router.get("/emails/{email_id}", response_model=EmailResponse)
async def get_email(
    email_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Get details of a specific email
    """
    try:
        from sqlalchemy import select
        result = await db.execute(
            select(Email).where(
                Email.id == email_id,
                Email.user_id == current_user.id
            )
        )
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Email not found"
            )
        
        return EmailResponse(
            id=str(email.id),
            connection_id=str(email.connection_id),
            external_id=email.external_id,
            subject=email.subject,
            sender=email.sender,
            sender_email=email.sender_email,
            recipients=email.recipients or [],
            cc=email.cc or [],
            bcc=email.bcc or [],
            sent_date=email.sent_date,
            received_date=email.received_date,
            folder=email.folder,
            has_attachments=email.has_attachments,
            attachment_count=email.attachment_count,
            is_read=email.is_read,
            is_starred=email.is_starred,
            labels=email.labels or [],
            created_at=email.created_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting email: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get email: {str(e)}"
        )


@router.get("/status")
async def get_sync_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_mock)
):
    """
    Get sync status for all connections
    """
    try:
        from sqlalchemy import select
        result = await db.execute(
            select(EmailConnection).where(
                EmailConnection.user_id == current_user.id
            )
        )
        connections = result.scalars().all()
        
        status_list = []
        for conn in connections:
            status_list.append({
                "connection_id": str(conn.id),
                "provider": conn.provider,
                "email_address": conn.email_address,
                "sync_status": conn.sync_status,
                "last_sync_at": conn.last_sync_at,
                "total_emails": conn.total_emails,
                "error_message": conn.sync_error_message
            })
        
        return {"connections": status_list}
    except Exception as e:
        logger.error(f"Error getting sync status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get sync status: {str(e)}"
        )
