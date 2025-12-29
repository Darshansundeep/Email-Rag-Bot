"""Email sync service with incremental sync support"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import asyncio

from app.models.email_connection import EmailConnection
from app.models.email import Email
from app.models.attachment import Attachment
from app.services.email.gmail_service import GmailService
from app.services.email.outlook_service import OutlookService
from app.services.email.local_parser import LocalEmailParser
from app.services.email.attachment_service import AttachmentService
from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailSyncService:
    """Unified email synchronization service"""
    
    def __init__(self):
        self.gmail_service = GmailService()
        self.outlook_service = OutlookService()
        self.local_parser = LocalEmailParser()
        self.attachment_service = AttachmentService()
        
        # Rate limiting settings
        self.max_emails_per_batch = 100
        self.sync_delay_between_batches = 1.0  # seconds
    
    async def sync_connection(
        self,
        db: AsyncSession,
        connection_id: str,
        force_full_sync: bool = False
    ) -> Dict[str, Any]:
        """
        Sync emails from a single connection
        
        Args:
            db: Database session
            connection_id: Email connection ID
            force_full_sync: Force full sync instead of incremental
            
        Returns:
            Dictionary containing sync results
        """
        try:
            # Get connection
            connection = await self._get_connection(db, connection_id)
            if not connection:
                raise ValueError(f"Connection not found: {connection_id}")
            
            # Update sync status
            connection.sync_status = "syncing"
            connection.sync_error_message = None
            await db.commit()
            
            logger.info(f"Starting sync for connection {connection_id} (provider: {connection.provider})")
            
            # Sync based on provider
            if connection.provider == "gmail":
                result = await self._sync_gmail(
                    db, connection, force_full_sync
                )
            elif connection.provider == "outlook":
                result = await self._sync_outlook(
                    db, connection, force_full_sync
                )
            elif connection.provider == "local":
                result = await self._sync_local(
                    db, connection, force_full_sync
                )
            else:
                raise ValueError(f"Unsupported provider: {connection.provider}")
            
            # Update connection with sync results
            connection.sync_status = "active"
            connection.last_sync_at = datetime.utcnow()
            connection.total_emails += result.get('emails_processed', 0)
            connection.last_email_count = result.get('total_emails', 0)
            
            await db.commit()
            
            logger.info(f"Sync completed for connection {connection_id}")
            return result
            
        except Exception as e:
            logger.error(f"Sync failed for connection {connection_id}: {str(e)}")
            
            # Update connection with error
            try:
                connection.sync_status = "error"
                connection.sync_error_message = str(e)
                await db.commit()
            except Exception as commit_error:
                logger.error(f"Error updating connection status: {str(commit_error)}")
            
            raise
    
    async def _sync_gmail(
        self,
        db: AsyncSession,
        connection: EmailConnection,
        force_full_sync: bool
    ) -> Dict[str, Any]:
        """Sync Gmail emails"""
        try:
            # Refresh token if needed
            if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
                logger.info("Refreshing Gmail access token")
                token_data = self.gmail_service.refresh_access_token(
                    connection.refresh_token
                )
                connection.access_token = token_data['access_token']
                connection.token_expires_at = datetime.fromtimestamp(
                    token_data['expires_in']
                )
                await db.commit()
            
            # Get Gmail service
            service = self.gmail_service.get_gmail_service(connection.access_token)
            
            # Get last sync info
            last_history_id = None
            if not force_full_sync and connection.last_sync_at:
                # Get last history ID from stored emails
                last_email = await self._get_last_email_by_connection(
                    db, connection.id
                )
                if last_email and hasattr(last_email, 'external_id'):
                    # We'll use history API for incremental sync
                    last_history_id = connection.last_email_count  # Use as proxy
            
            # Fetch emails
            emails_processed = 0
            emails_added = 0
            emails_updated = 0
            errors = []
            
            page_token = None
            while True:
                # Fetch batch of emails
                result = await self.gmail_service.fetch_emails(
                    service,
                    max_results=self.max_emails_per_batch,
                    page_token=page_token,
                    last_history_id=last_history_id
                )
                
                messages = result.get('messages', [])
                if not messages:
                    break
                
                # Process each email
                for msg in messages:
                    try:
                        # Get email details
                        email_data = await self.gmail_service.get_email_details(
                            service, msg['id']
                        )
                        
                        # Store email
                        stored = await self._store_email(
                            db, connection, email_data
                        )
                        
                        if stored == 'created':
                            emails_added += 1
                        elif stored == 'updated':
                            emails_updated += 1
                        
                        emails_processed += 1
                        
                    except Exception as e:
                        error_msg = f"Error processing email {msg.get('id')}: {str(e)}"
                        logger.error(error_msg)
                        errors.append(error_msg)
                
                # Check for next page
                page_token = result.get('next_page_token')
                if not page_token:
                    break
                
                # Delay between batches to respect rate limits
                await asyncio.sleep(self.sync_delay_between_batches)
            
            return {
                'emails_processed': emails_processed,
                'emails_added': emails_added,
                'emails_updated': emails_updated,
                'errors': errors,
                'total_emails': await self._get_email_count(db, connection.id)
            }
            
        except Exception as e:
            logger.error(f"Gmail sync error: {str(e)}")
            raise
    
    async def _sync_outlook(
        self,
        db: AsyncSession,
        connection: EmailConnection,
        force_full_sync: bool
    ) -> Dict[str, Any]:
        """Sync Outlook emails"""
        try:
            # Refresh token if needed
            if connection.token_expires_at and connection.token_expires_at < datetime.utcnow():
                logger.info("Refreshing Outlook access token")
                token_data = await self.outlook_service.refresh_access_token(
                    connection.refresh_token
                )
                connection.access_token = token_data['access_token']
                connection.token_expires_at = datetime.fromtimestamp(
                    token_data['expires_in']
                )
                await db.commit()
            
            # Get delta link for incremental sync
            delta_link = None
            if not force_full_sync and connection.last_sync_at:
                # Store delta link in connection metadata (simplified)
                delta_link = None  # Would be stored in connection metadata
            
            # Fetch emails
            emails_processed = 0
            emails_added = 0
            emails_updated = 0
            errors = []
            
            skip = 0
            while True:
                # Fetch batch of emails
                result = await self.outlook_service.fetch_emails(
                    connection.access_token,
                    max_results=self.max_emails_per_batch,
                    skip=skip,
                    delta_link=delta_link
                )
                
                messages = result.get('messages', [])
                if not messages:
                    break
                
                # Process each email
                for msg in messages:
                    try:
                        # Get email details
                        email_data = await self.outlook_service.get_email_details(
                            connection.access_token, msg['id']
                        )
                        
                        # Store email
                        stored = await self._store_email(
                            db, connection, email_data
                        )
                        
                        if stored == 'created':
                            emails_added += 1
                        elif stored == 'updated':
                            emails_updated += 1
                        
                        emails_processed += 1
                        
                    except Exception as e:
                        error_msg = f"Error processing email {msg.get('id')}: {str(e)}"
                        logger.error(error_msg)
                        errors.append(error_msg)
                
                # Check for next page
                next_link = result.get('next_link')
                delta_link = result.get('delta_link')
                
                if not next_link and not delta_link:
                    break
                
                skip += self.max_emails_per_batch
                
                # Delay between batches to respect rate limits
                await asyncio.sleep(self.sync_delay_between_batches)
            
            return {
                'emails_processed': emails_processed,
                'emails_added': emails_added,
                'emails_updated': emails_updated,
                'errors': errors,
                'total_emails': await self._get_email_count(db, connection.id)
            }
            
        except Exception as e:
            logger.error(f"Outlook sync error: {str(e)}")
            raise
    
    async def _sync_local(
        self,
        db: AsyncSession,
        connection: EmailConnection,
        force_full_sync: bool
    ) -> Dict[str, Any]:
        """Sync local email files"""
        try:
            # Get directory path from connection
            directory_path = connection.email_address  # Using email_address as path for local
            
            # Scan directory for email files
            email_files = await self.local_parser.scan_local_directory(
                directory_path,
                recursive=True
            )
            
            emails_processed = 0
            emails_added = 0
            emails_updated = 0
            errors = []
            
            # Process each file
            for file_path in email_files:
                try:
                    # Check if file was modified since last sync
                    if not force_full_sync and connection.last_sync_at:
                        mod_time = await self.local_parser.get_file_modification_time(
                            file_path
                        )
                        if mod_time and mod_time < connection.last_sync_at:
                            logger.debug(f"Skipping unchanged file: {file_path}")
                            continue
                    
                    # Parse email file
                    if file_path.lower().endswith('.eml'):
                        email_data = await self.local_parser.parse_eml_file(file_path)
                    elif file_path.lower().endswith('.msg'):
                        email_data = await self.local_parser.parse_msg_file(file_path)
                    else:
                        continue
                    
                    # Store email
                    stored = await self._store_email(
                        db, connection, email_data
                    )
                    
                    if stored == 'created':
                        emails_added += 1
                    elif stored == 'updated':
                        emails_updated += 1
                    
                    emails_processed += 1
                    
                except Exception as e:
                    error_msg = f"Error processing file {file_path}: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)
            
            return {
                'emails_processed': emails_processed,
                'emails_added': emails_added,
                'emails_updated': emails_updated,
                'errors': errors,
                'total_emails': await self._get_email_count(db, connection.id)
            }
            
        except Exception as e:
            logger.error(f"Local sync error: {str(e)}")
            raise
    
    async def _store_email(
        self,
        db: AsyncSession,
        connection: EmailConnection,
        email_data: Dict[str, Any]
    ) -> str:
        """
        Store email in database
        
        Args:
            db: Database session
            connection: Email connection
            email_data: Email data from provider
            
        Returns:
            'created', 'updated', or 'skipped'
        """
        try:
            # Check if email already exists
            existing_email = await self._get_email_by_external_id(
                db, connection.id, email_data['external_id']
            )
            
            if existing_email:
                # Update existing email
                existing_email.subject = email_data.get('subject')
                existing_email.sender = email_data.get('sender')
                existing_email.sender_email = email_data.get('sender_email')
                existing_email.recipients = email_data.get('recipients', [])
                existing_email.cc = email_data.get('cc', [])
                existing_email.bcc = email_data.get('bcc', [])
                existing_email.sent_date = email_data.get('sent_date')
                existing_email.received_date = email_data.get('received_date')
                existing_email.folder = email_data.get('folder')
                existing_email.has_attachments = email_data.get('has_attachments', False)
                existing_email.attachment_count = email_data.get('attachment_count', 0)
                existing_email.is_read = email_data.get('is_read')
                existing_email.is_starred = email_data.get('is_starred')
                existing_email.labels = email_data.get('labels', [])
                existing_email.updated_at = datetime.utcnow()
                
                await db.commit()
                logger.debug(f"Updated email: {existing_email.id}")
                return 'updated'
            else:
                # Create new email
                new_email = Email(
                    user_id=connection.user_id,
                    connection_id=connection.id,
                    external_id=email_data.get('external_id'),
                    subject=email_data.get('subject'),
                    sender=email_data.get('sender'),
                    sender_email=email_data.get('sender_email'),
                    recipients=email_data.get('recipients', []),
                    cc=email_data.get('cc', []),
                    bcc=email_data.get('bcc', []),
                    sent_date=email_data.get('sent_date'),
                    received_date=email_data.get('received_date'),
                    folder=email_data.get('folder'),
                    has_attachments=email_data.get('has_attachments', False),
                    attachment_count=email_data.get('attachment_count', 0),
                    size_bytes=email_data.get('size_bytes'),
                    is_read=email_data.get('is_read'),
                    is_starred=email_data.get('is_starred'),
                    labels=email_data.get('labels', []),
                    thread_id=email_data.get('thread_id')
                )
                
                db.add(new_email)
                await db.commit()
                await db.refresh(new_email)
                
                logger.debug(f"Created email: {new_email.id}")
                
                # Process attachments if any
                if email_data.get('has_attachments'):
                    await self._process_attachments(
                        db, connection, new_email.id, email_data
                    )
                
                return 'created'
                
        except Exception as e:
            await db.rollback()
            logger.error(f"Error storing email: {str(e)}")
            raise
    
    async def _process_attachments(
        self,
        db: AsyncSession,
        connection: EmailConnection,
        email_id: str,
        email_data: Dict[str, Any]
    ):
        """Process and store email attachments"""
        try:
            attachments = email_data.get('attachments', [])
            
            for att in attachments:
                # Download attachment content
                if connection.provider == 'gmail':
                    service = self.gmail_service.get_gmail_service(
                        connection.access_token
                    )
                    content = await self.gmail_service.download_attachment(
                        service,
                        att.get('message_id'),
                        att.get('attachment_id')
                    )
                elif connection.provider == 'outlook':
                    content = await self.outlook_service.download_attachment(
                        connection.access_token,
                        att.get('message_id'),
                        att.get('attachment_id')
                    )
                elif connection.provider == 'local':
                    # For local files, attachments are embedded
                    content = None  # Would need special handling
                
                if content:
                    # Save attachment
                    attachment_data = await self.attachment_service.save_attachment(
                        email_id=email_id,
                        user_id=connection.user_id,
                        filename=att.get('filename'),
                        content_type=att.get('content_type'),
                        content=content
                    )
                    
                    # Extract text from attachment
                    extracted_text = await self.attachment_service.extract_text_from_attachment(
                        attachment_data['storage_path'],
                        att.get('content_type')
                    )
                    
                    # Create attachment record
                    await self.attachment_service.create_attachment_record(
                        db, email_id, connection.user_id,
                        attachment_data, extracted_text
                    )
                    
        except Exception as e:
            logger.error(f"Error processing attachments: {str(e)}")
            # Don't fail entire sync if attachment processing fails
    
    async def _get_connection(
        self,
        db: AsyncSession,
        connection_id: str
    ) -> Optional[EmailConnection]:
        """Get email connection by ID"""
        result = await db.execute(
            select(EmailConnection).where(EmailConnection.id == connection_id)
        )
        return result.scalar_one_or_none()
    
    async def _get_email_by_external_id(
        self,
        db: AsyncSession,
        connection_id: str,
        external_id: str
    ) -> Optional[Email]:
        """Get email by external ID"""
        result = await db.execute(
            select(Email).where(
                and_(
                    Email.connection_id == connection_id,
                    Email.external_id == external_id
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def _get_last_email_by_connection(
        self,
        db: AsyncSession,
        connection_id: str
    ) -> Optional[Email]:
        """Get last synced email for a connection"""
        result = await db.execute(
            select(Email)
            .where(Email.connection_id == connection_id)
            .order_by(Email.received_date.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def _get_email_count(
        self,
        db: AsyncSession,
        connection_id: str
    ) -> int:
        """Get total email count for a connection"""
        result = await db.execute(
            select(Email.id)
            .where(Email.connection_id == connection_id)
        )
        return len(result.all())
    
    async def sync_all_connections(
        self,
        db: AsyncSession,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Sync all connections for a user
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            Dictionary containing aggregate sync results
        """
        try:
            # Get all active connections for user
            result = await db.execute(
                select(EmailConnection).where(
                    and_(
                        EmailConnection.user_id == user_id,
                        EmailConnection.sync_status == 'active'
                    )
                )
            )
            connections = result.scalars().all()
            
            total_results = {
                'connections_synced': 0,
                'total_emails_processed': 0,
                'total_emails_added': 0,
                'total_emails_updated': 0,
                'total_errors': [],
                'connection_results': []
            }
            
            # Sync each connection
            for connection in connections:
                try:
                    result = await self.sync_connection(
                        db, str(connection.id), force_full_sync=False
                    )
                    
                    total_results['connections_synced'] += 1
                    total_results['total_emails_processed'] += result.get('emails_processed', 0)
                    total_results['total_emails_added'] += result.get('emails_added', 0)
                    total_results['total_emails_updated'] += result.get('emails_updated', 0)
                    total_results['total_errors'].extend(result.get('errors', []))
                    
                    total_results['connection_results'].append({
                        'connection_id': str(connection.id),
                        'provider': connection.provider,
                        'result': result
                    })
                    
                except Exception as e:
                    error_msg = f"Failed to sync connection {connection.id}: {str(e)}"
                    logger.error(error_msg)
                    total_results['total_errors'].append(error_msg)
            
            logger.info(f"Synced {total_results['connections_synced']} connections")
            return total_results
            
        except Exception as e:
            logger.error(f"Error syncing all connections: {str(e)}")
            raise
