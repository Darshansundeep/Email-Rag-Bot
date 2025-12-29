"""Microsoft Graph API service for Outlook integration"""
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import base64

import msal
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class OutlookService:
    """Microsoft Graph API integration service for Outlook"""
    
    SCOPES = [
        'https://graph.microsoft.com/Mail.Read',
        'https://graph.microsoft.com/Mail.ReadWrite',
        'offline_access'
    ]
    
    def __init__(self):
        self.client_id = settings.MICROSOFT_CLIENT_ID
        self.client_secret = settings.MICROSOFT_CLIENT_SECRET
        self.authority = f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}"
        self.redirect_uri = settings.MICROSOFT_REDIRECT_URI
        
    def get_authorization_url(self, state: Optional[str] = None) -> Dict[str, str]:
        """
        Generate OAuth 2.0 authorization URL for Microsoft Graph
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Dictionary containing authorization_url and state
        """
        try:
            app = msal.ConfidentialClientApplication(
                client_id=self.client_id,
                authority=self.authority,
                client_credential=self.client_secret
            )
            
            if state is None:
                import secrets
                state = secrets.token_urlsafe(32)
            
            authorization_url = app.get_authorization_request_url(
                scopes=self.SCOPES,
                state=state,
                redirect_uri=self.redirect_uri,
                prompt='consent'
            )
            
            logger.info(f"Generated Outlook authorization URL with state: {state}")
            return {
                "authorization_url": authorization_url,
                "state": state
            }
        except Exception as e:
            logger.error(f"Error generating Outlook authorization URL: {str(e)}")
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
            app = msal.ConfidentialClientApplication(
                client_id=self.client_id,
                authority=self.authority,
                client_credential=self.client_secret
            )
            
            result = app.acquire_token_by_authorization_code(
                code=code,
                scopes=self.SCOPES,
                redirect_uri=self.redirect_uri
            )
            
            if "error" in result:
                logger.error(f"Token acquisition failed: {result.get('error_description')}")
                raise Exception(f"Token acquisition failed: {result.get('error_description')}")
            
            # Calculate expiration time
            expires_in = result.get("expires_in", 3600)
            expires_at = datetime.now().timestamp() + expires_in
            
            token_data = {
                "access_token": result.get("access_token"),
                "refresh_token": result.get("refresh_token"),
                "expires_in": expires_at,
                "token_type": result.get("token_type", "Bearer"),
                "scope": " ".join(result.get("scope", []))
            }
            
            logger.info("Successfully exchanged authorization code for tokens")
            return token_data
        except Exception as e:
            logger.error(f"Error exchanging authorization code: {str(e)}")
            raise
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh access token using refresh token
        
        Args:
            refresh_token: Refresh token from initial OAuth flow
            
        Returns:
            Dictionary containing new access_token and expires_in
        """
        try:
            app = msal.ConfidentialClientApplication(
                client_id=self.client_id,
                authority=self.authority,
                client_credential=self.client_secret
            )
            
            result = app.acquire_token_by_refresh_token(
                refresh_token=refresh_token,
                scopes=self.SCOPES
            )
            
            if "error" in result:
                logger.error(f"Token refresh failed: {result.get('error_description')}")
                raise Exception(f"Token refresh failed: {result.get('error_description')}")
            
            # Calculate expiration time
            expires_in = result.get("expires_in", 3600)
            expires_at = datetime.now().timestamp() + expires_in
            
            token_data = {
                "access_token": result.get("access_token"),
                "expires_in": expires_at,
                "token_type": result.get("token_type", "Bearer")
            }
            
            logger.info("Successfully refreshed Outlook access token")
            return token_data
        except Exception as e:
            logger.error(f"Error refreshing access token: {str(e)}")
            raise
    
    async def fetch_emails(
        self,
        access_token: str,
        max_results: int = 100,
        skip: int = 0,
        filter_query: Optional[str] = None,
        delta_link: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Fetch emails from Outlook with pagination support
        
        Args:
            access_token: Valid access token
            max_results: Maximum number of emails to fetch
            skip: Number of emails to skip (for pagination)
            filter_query: OData filter query
            delta_link: Delta link for incremental sync
            
        Returns:
            Dictionary containing messages, next_link, and delta_link
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            if delta_link:
                # Use delta link for incremental sync
                url = delta_link
            else:
                # Regular query
                url = "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages"
            
            params = {
                "$top": max_results,
                "$skip": skip,
                "$select": "id,subject,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime,sentDateTime,hasAttachments,attachmentCount,conversationId,isRead,isFlagged,webLink",
                "$orderby": "receivedDateTime desc"
            }
            
            if filter_query:
                params["$filter"] = filter_query
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=30.0
                )
                
                if response.status_code == 401:
                    raise Exception("Access token expired or invalid")
                
                response.raise_for_status()
                data = response.json()
            
            messages = data.get("value", [])
            next_link = data.get("@odata.nextLink")
            delta_link = data.get("@odata.deltaLink")
            
            return {
                "messages": messages,
                "next_link": next_link,
                "delta_link": delta_link
            }
        except httpx.HTTPStatusError as e:
            logger.error(f"Outlook API error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error fetching emails: {str(e)}")
            raise
    
    async def get_email_details(self, access_token: str, message_id: str) -> Dict[str, Any]:
        """
        Get full email details including headers and body
        
        Args:
            access_token: Valid access token
            message_id: Outlook message ID
            
        Returns:
            Dictionary containing email metadata and content
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            url = f"https://graph.microsoft.com/v1.0/me/messages/{message_id}"
            params = {
                "$expand": "attachments",
                "$select": "id,subject,from,toRecipients,ccRecipients,bccRecipients,receivedDateTime,sentDateTime,hasAttachments,attachmentCount,body,bodyPreview,conversationId,isRead,isFlagged,importance,webLink"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=30.0
                )
                
                response.raise_for_status()
                message = response.json()
            
            # Parse sender
            from_data = message.get("from", {})
            sender_email = from_data.get("emailAddress", {}).get("address", "")
            sender_name = from_data.get("emailAddress", {}).get("name", "")
            sender = f"{sender_name} <{sender_email}>" if sender_name else sender_email
            
            # Parse recipients
            recipients = self._parse_recipients(message.get("toRecipients", []))
            cc = self._parse_recipients(message.get("ccRecipients", []))
            bcc = self._parse_recipients(message.get("bccRecipients", []))
            
            # Parse dates
            sent_date_str = message.get("sentDateTime")
            received_date_str = message.get("receivedDateTime")
            
            sent_date = datetime.fromisoformat(sent_date_str.replace('Z', '+00:00')) if sent_date_str else None
            received_date = datetime.fromisoformat(received_date_str.replace('Z', '+00:00')) if received_date_str else None
            
            # Extract body
            body_content = message.get("body", {})
            body = body_content.get("content", "")
            body_type = body_content.get("contentType", "text")
            
            # Extract attachments
            attachments_data = message.get("attachments", [])
            attachments = []
            for att in attachments_data:
                attachments.append({
                    'filename': att.get('name'),
                    'content_type': att.get('contentType', 'application/octet-stream'),
                    'size': att.get('size', 0),
                    'attachment_id': att.get('id'),
                    'message_id': message_id,
                    'is_inline': att.get('isInline', False)
                })
            
            has_attachments = message.get("hasAttachments", False)
            attachment_count = message.get("attachmentCount", 0)
            
            # Get conversation ID (similar to thread ID)
            thread_id = message.get("conversationId", "")
            
            # Folder (default to inbox for now)
            folder = "inbox"
            
            email_data = {
                "external_id": message_id,
                "subject": message.get("subject", ""),
                "sender": sender,
                "sender_email": sender_email,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "sent_date": sent_date,
                "received_date": received_date,
                "folder": folder,
                "has_attachments": has_attachments,
                "attachment_count": attachment_count,
                "body": body,
                "body_type": body_type,
                "thread_id": thread_id,
                "is_read": message.get("isRead", False),
                "is_starred": message.get("isFlagged", False),
                "importance": message.get("importance", "normal"),
                "attachments": attachments
            }
            
            return email_data
        except httpx.HTTPStatusError as e:
            logger.error(f"Error getting email details for {message_id}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error parsing email {message_id}: {str(e)}")
            raise
    
    async def download_attachment(
        self,
        access_token: str,
        message_id: str,
        attachment_id: str
    ) -> bytes:
        """
        Download attachment content
        
        Args:
            access_token: Valid access token
            message_id: Outlook message ID
            attachment_id: Outlook attachment ID
            
        Returns:
            Attachment content as bytes
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            url = f"https://graph.microsoft.com/v1.0/me/messages/{message_id}/attachments/{attachment_id}"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    timeout=60.0
                )
                
                response.raise_for_status()
                attachment_data = response.json()
            
            # Extract content bytes
            content_bytes = base64.b64decode(attachment_data.get("contentBytes", ""))
            
            logger.info(f"Downloaded attachment {attachment_id} from message {message_id}")
            return content_bytes
        except httpx.HTTPStatusError as e:
            logger.error(f"Error downloading attachment: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error downloading attachment: {str(e)}")
            raise
    
    async def get_folders(self, access_token: str) -> List[Dict[str, Any]]:
        """
        Get list of Outlook mail folders
        
        Args:
            access_token: Valid access token
            
        Returns:
            List of folder objects
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            url = "https://graph.microsoft.com/v1.0/me/mailFolders"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    timeout=30.0
                )
                
                response.raise_for_status()
                data = response.json()
            
            folders = []
            for folder in data.get("value", []):
                folders.append({
                    "id": folder.get("id"),
                    "name": folder.get("displayName"),
                    "unread_count": folder.get("unreadItemCount", 0),
                    "total_count": folder.get("totalItemCount", 0)
                })
            
            return folders
        except httpx.HTTPStatusError as e:
            logger.error(f"Error getting folders: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error getting folders: {str(e)}")
            raise
    
    async def get_profile(self, access_token: str) -> Dict[str, Any]:
        """
        Get Outlook user profile
        
        Args:
            access_token: Valid access token
            
        Returns:
            Dictionary containing user profile information
        """
        try:
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            url = "https://graph.microsoft.com/v1.0/me"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url,
                    headers=headers,
                    timeout=30.0
                )
                
                response.raise_for_status()
                profile = response.json()
            
            return {
                "email_address": profile.get("mail", ""),
                "display_name": profile.get("displayName", ""),
                "user_principal_name": profile.get("userPrincipalName", "")
            }
        except httpx.HTTPStatusError as e:
            logger.error(f"Error getting Outlook profile: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error getting Outlook profile: {str(e)}")
            raise
    
    def _parse_recipients(self, recipients: List[Dict[str, Any]]) -> List[str]:
        """Parse recipient list from Outlook format"""
        emails = []
        for recipient in recipients:
            email_data = recipient.get("emailAddress", {})
            email = email_data.get("address", "")
            if email:
                emails.append(email)
        return emails
