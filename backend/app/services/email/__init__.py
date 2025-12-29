"""Email integration services"""
from .gmail_service import GmailService
from .outlook_service import OutlookService
from .local_parser import LocalEmailParser
from .sync_service import EmailSyncService
from .attachment_service import AttachmentService

__all__ = [
    "GmailService",
    "OutlookService",
    "LocalEmailParser",
    "EmailSyncService",
    "AttachmentService",
]
