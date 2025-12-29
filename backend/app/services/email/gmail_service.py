"""Gmail API service with OAuth 2.0 flow"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import base64

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import email

from app.core.config import settings

logger = logging.getLogger(__name__)


class GmailService:
    """Gmail API integration service"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.modify'
    ]
    
    def __init__(self):
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET
        self.redirect_uri = settings.GOOGLE_REDIRECT_URI
        
    def get_authorization_url(self, state: Optional[str] = None) -> Dict[str, str]:
        """
        Generate OAuth 2.0 authorization URL for Gmail
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Dictionary containing authorization_url and state
        """
        try:
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [self.redirect_uri]
                    }
                },
                scopes=self.SCOPES
            )
            
            flow.redirect_uri = self.redirect_uri
            
            if state is None:
                import secrets
                state = secrets.token_urlsafe(32)
            
            authorization_url, state = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true',
                state=state,
                prompt='consent'
            )
            
            logger.info(f"Generated Gmail authorization URL with state: {state}")
            return {
                "authorization_url": authorization_url,
                "state": state
            }
        except Exception as e:
            logger.error(f"Error generating Gmail authorization URL: {str(e)}")
            raise
    
    async def exchange_code_for_tokens(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access and refresh tokens
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Dictionary containing access_token, refresh_token, and expires_in
        """
        try:
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [self.redirect_uri]
                    }
                },
                scopes=self.SCOPES
            )
            
            flow.redirect_uri = self.redirect_uri
            flow.fetch_token(code=code)
            
            credentials = flow.credentials
            
            token_data = {
                "access_token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "expires_in": credentials.expiry.timestamp() if credentials.expiry else None,
                "token_type": "Bearer",
                "scope": " ".join(credentials.scopes)
            }
            
            logger.info("Successfully exchanged authorization code for tokens")
            return token_data
        except Exception as e:
            logger.error(f"Error exchanging authorization code: {str(e)}")
            raise
    
    def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh access token using refresh token
        
        Args:
            refresh_token: Refresh token from initial OAuth flow
            
        Returns:
            Dictionary containing new access_token and expires_in
        """
        try:
            credentials = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=self.SCOPES
            )
            
            credentials.refresh(None)  # Uses default HTTP client
            
            token_data = {
                "access_token": credentials.token,
                "expires_in": credentials.expiry.timestamp() if credentials.expiry else None,
                "token_type": "Bearer"
            }
            
            logger.info("Successfully refreshed Gmail access token")
            return token_data
        except Exception as e:
            logger.error(f"Error refreshing access token: {str(e)}")
            raise
    
    def get_gmail_service(self, access_token: str):
        """
        Get authenticated Gmail API service
        
        Args:
            access_token: Valid access token
            
        Returns:
            Gmail API service object
        """
        try:
            credentials = Credentials(token=access_token)
            service = build('gmail', 'v1', credentials=credentials)
            return service
        except Exception as e:
            logger.error(f"Error creating Gmail service: {str(e)}")
            raise
    
    async def fetch_emails(
        self,
        service,
        max_results: int = 100,
        page_token: Optional[str] = None,
        query: Optional[str] = None,
        last_history_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Fetch emails from Gmail with pagination support
        
        Args:
            service: Authenticated Gmail service
            max_results: Maximum number of emails to fetch
            page_token: Pagination token for next page
            query: Gmail search query (e.g., 'after:2024-01-01')
            last_history_id: Last history ID for incremental sync
            
        Returns:
            Dictionary containing messages and next_page_token
        """
        try:
            # Build query for incremental sync
            gmail_query = query or ""
            
            if last_history_id:
                # Use history API for incremental sync
                history = service.users().history().list(
                    userId='me',
                    startHistoryId=last_history_id,
                    maxResults=max_results
                ).execute()
                
                messages = []
                for history_item in history.get('history', []):
                    for message in history_item.get('messages', []):
                        messages.append({'id': message['id']})
                
                return {
                    "messages": messages,
                    "next_page_token": None,
                    "history_id": history.get('historyId')
                }
            else:
                # Regular list query
                results = service.users().messages().list(
                    userId='me',
                    q=gmail_query,
                    maxResults=max_results,
                    pageToken=page_token
                ).execute()
                
                messages = results.get('messages', [])
                next_page_token = results.get('nextPageToken')
                
                return {
                    "messages": messages,
                    "next_page_token": next_page_token
                }
        except HttpError as e:
            logger.error(f"Gmail API error: {str(e)}")
            if e.resp.status == 401:
                raise Exception("Access token expired or invalid")
            raise
        except Exception as e:
            logger.error(f"Error fetching emails: {str(e)}")
            raise
    
    async def get_email_details(self, service, message_id: str) -> Dict[str, Any]:
        """
        Get full email details including headers and body
        
        Args:
            service: Authenticated Gmail service
            message_id: Gmail message ID
            
        Returns:
            Dictionary containing email metadata and content
        """
        try:
            message = service.users().messages().get(
                userId='me',
                id=message_id,
                format='full',
                metadataHeaders=['From', 'To', 'Cc', 'Bcc', 'Subject', 'Date']
            ).execute()
            
            # Extract headers
            headers = {}
            for header in message.get('payload', {}).get('headers', []):
                headers[header['name']] = header['value']
            
            # Extract email body
            body = self._extract_email_body(message.get('payload', {}))
            
            # Extract labels
            labels = message.get('labelIds', [])
            
            # Get thread ID
            thread_id = message.get('threadId')
            
            # Get internal date
            internal_date = int(message.get('internalDate', 0))
            sent_date = datetime.fromtimestamp(internal_date / 1000)
            
            # Get history ID
            history_id = message.get('historyId')
            
            # Parse sender
            sender = headers.get('From', '')
            sender_email = self._extract_email_address(sender)
            
            # Parse recipients
            recipients = self._parse_email_addresses(headers.get('To', ''))
            cc = self._parse_email_addresses(headers.get('Cc', ''))
            bcc = self._parse_email_addresses(headers.get('Bcc', ''))
            
            # Check for attachments
            payload = message.get('payload', {})
            attachments = self._extract_attachments(payload, message_id, service)
            has_attachments = len(attachments) > 0
            
            email_data = {
                "external_id": message_id,
                "subject": headers.get('Subject', ''),
                "sender": sender,
                "sender_email": sender_email,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "sent_date": sent_date,
                "received_date": sent_date,
                "folder": self._get_folder_from_labels(labels),
                "has_attachments": has_attachments,
                "attachment_count": len(attachments),
                "body": body,
                "labels": labels,
                "thread_id": thread_id,
                "history_id": history_id,
                "is_read": 'UNREAD' not in labels,
                "is_starred": 'STARRED' in labels,
                "attachments": attachments
            }
            
            return email_data
        except HttpError as e:
            logger.error(f"Error getting email details for {message_id}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error parsing email {message_id}: {str(e)}")
            raise
    
    def _extract_email_body(self, payload: Dict[str, Any]) -> str:
        """Extract email body from payload"""
        body = ""
        
        if 'body' in payload and 'data' in payload['body']:
            # Direct body
            body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors='ignore')
        elif 'parts' in payload:
            # Multipart email
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')
                
                if mime_type == 'text/plain' or mime_type == 'text/html':
                    if 'body' in part and 'data' in part['body']:
                        decoded = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                        body += decoded + "\n"
                elif 'parts' in part:
                    # Nested parts
                    body += self._extract_email_body(part)
        
        return body.strip()
    
    def _extract_attachments(
        self,
        payload: Dict[str, Any],
        message_id: str,
        service
    ) -> List[Dict[str, Any]]:
        """Extract attachment metadata from email"""
        attachments = []
        
        if 'parts' in payload:
            for i, part in enumerate(payload['parts']):
                if 'filename' in part and part['filename']:
                    attachment_id = part.get('body', {}).get('attachmentId')
                    if attachment_id:
                        attachments.append({
                            'filename': part['filename'],
                            'content_type': part.get('mimeType', 'application/octet-stream'),
                            'size': part.get('body', {}).get('size', 0),
                            'attachment_id': attachment_id,
                            'message_id': message_id
                        })
                elif 'parts' in part:
                    attachments.extend(self._extract_attachments(part, message_id, service))
        
        return attachments
    
    async def download_attachment(
        self,
        service,
        message_id: str,
        attachment_id: str
    ) -> bytes:
        """
        Download attachment content
        
        Args:
            service: Authenticated Gmail service
            message_id: Gmail message ID
            attachment_id: Gmail attachment ID
            
        Returns:
            Attachment content as bytes
        """
        try:
            attachment = service.users().messages().attachments().get(
                userId='me',
                messageId=message_id,
                id=attachment_id
            ).execute()
            
            data = base64.urlsafe_b64decode(attachment['data'])
            logger.info(f"Downloaded attachment {attachment_id} from message {message_id}")
            return data
        except HttpError as e:
            logger.error(f"Error downloading attachment: {str(e)}")
            raise
    
    def _extract_email_address(self, address_string: str) -> str:
        """Extract email address from address string"""
        import re
        match = re.search(r'<([^>]+)>', address_string)
        if match:
            return match.group(1)
        return address_string.strip()
    
    def _parse_email_addresses(self, address_string: str) -> List[str]:
        """Parse multiple email addresses from address string"""
        if not address_string:
            return []
        
        addresses = []
        parts = address_string.split(',')
        for part in parts:
            email = self._extract_email_address(part.strip())
            if email:
                addresses.append(email)
        
        return addresses
    
    def _get_folder_from_labels(self, labels: List[str]) -> str:
        """Determine folder from Gmail labels"""
        if 'INBOX' in labels:
            return 'inbox'
        elif 'SENT' in labels:
            return 'sent'
        elif 'DRAFT' in labels:
            return 'drafts'
        elif 'SPAM' in labels:
            return 'spam'
        elif 'TRASH' in labels:
            return 'trash'
        elif 'IMPORTANT' in labels:
            return 'important'
        else:
            return 'all_mail'
    
    async def get_profile(self, service) -> Dict[str, Any]:
        """
        Get Gmail user profile
        
        Args:
            service: Authenticated Gmail service
            
        Returns:
            Dictionary containing user profile information
        """
        try:
            profile = service.users().getProfile(userId='me').execute()
            return {
                "email_address": profile.get('emailAddress'),
                "messages_total": profile.get('messagesTotal'),
                "threads_total": profile.get('threadsTotal'),
                "history_id": profile.get('historyId')
            }
        except HttpError as e:
            logger.error(f"Error getting Gmail profile: {str(e)}")
            raise
