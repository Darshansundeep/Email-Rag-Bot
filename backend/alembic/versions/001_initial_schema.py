"""Initial schema

Revision ID: 001
Revises: 
Create Date: 2025-12-27 17:42:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), onupdate=sa.text('NOW()'))
    )
    
    # Create email_connections table
    op.create_table(
        'email_connections',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('email_address', sa.String(255), nullable=False),
        sa.Column('display_name', sa.String(255)),
        sa.Column('access_token', sa.Text()),
        sa.Column('refresh_token', sa.Text()),
        sa.Column('token_expires_at', sa.DateTime(timezone=True)),
        sa.Column('last_sync_at', sa.DateTime(timezone=True)),
        sa.Column('sync_status', sa.String(50), server_default='active'),
        sa.Column('sync_error_message', sa.Text()),
        sa.Column('total_emails', sa.Integer(), server_default='0'),
        sa.Column('last_email_count', sa.Integer(), server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), onupdate=sa.text('NOW()'))
    )
    
    # Create indexes for email_connections
    op.create_index('ix_email_connections_user_id', 'email_connections', ['user_id'])
    
    # Create emails table
    op.create_table(
        'emails',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('connection_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('email_connections.id', ondelete='CASCADE'), nullable=False),
        sa.Column('external_id', sa.String(255)),
        sa.Column('subject', sa.Text()),
        sa.Column('sender', sa.String(255)),
        sa.Column('sender_email', sa.String(255)),
        sa.Column('recipients', sa.ARRAY(sa.String())),
        sa.Column('cc', sa.ARRAY(sa.String())),
        sa.Column('bcc', sa.ARRAY(sa.String())),
        sa.Column('sent_date', sa.DateTime(timezone=True)),
        sa.Column('received_date', sa.DateTime(timezone=True)),
        sa.Column('folder', sa.String(100)),
        sa.Column('has_attachments', sa.Boolean(), server_default='false'),
        sa.Column('attachment_count', sa.Integer(), server_default='0'),
        sa.Column('size_bytes', sa.Integer()),
        sa.Column('is_read', sa.Boolean()),
        sa.Column('is_starred', sa.Boolean()),
        sa.Column('labels', sa.ARRAY(sa.String())),
        sa.Column('thread_id', sa.String(255)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), onupdate=sa.text('NOW()'))
    )
    
    # Create indexes for emails
    op.create_index('ix_emails_user_id', 'emails', ['user_id'])
    op.create_index('ix_emails_connection_id', 'emails', ['connection_id'])
    op.create_index('ix_emails_received_date', 'emails', ['received_date'])
    
    # Create attachments table
    op.create_table(
        'attachments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('email_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('emails.id', ondelete='CASCADE'), nullable=False),
        sa.Column('filename', sa.String(255)),
        sa.Column('content_type', sa.String(100)),
        sa.Column('size_bytes', sa.Integer()),
        sa.Column('storage_path', sa.Text()),
        sa.Column('extracted_text', sa.Text()),
        sa.Column('embedding_status', sa.String(50)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False)
    )
    
    # Create indexes for attachments
    op.create_index('ix_attachments_user_id', 'attachments', ['user_id'])
    op.create_index('ix_attachments_email_id', 'attachments', ['email_id'])
    
    # Create query_history table
    op.create_table(
        'query_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('query_text', sa.Text(), nullable=False),
        sa.Column('query_type', sa.String(50)),
        sa.Column('response_text', sa.Text()),
        sa.Column('response_metadata', postgresql.JSONB()),
        sa.Column('processing_time_ms', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False)
    )
    
    # Create indexes for query_history
    op.create_index('ix_query_history_user_id', 'query_history', ['user_id'])
    
    # Create reports table
    op.create_table(
        'reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('report_type', sa.String(50)),
        sa.Column('title', sa.String(255)),
        sa.Column('description', sa.Text()),
        sa.Column('parameters', postgresql.JSONB()),
        sa.Column('file_path', sa.Text()),
        sa.Column('file_size_bytes', sa.Integer()),
        sa.Column('status', sa.String(50)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True))
    )
    
    # Create indexes for reports
    op.create_index('ix_reports_user_id', 'reports', ['user_id'])
    
    # Create llm_configurations table
    op.create_table(
        'llm_configurations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('api_endpoint', sa.Text()),
        sa.Column('api_key_encrypted', sa.Text()),
        sa.Column('embedding_model', sa.String(100)),
        sa.Column('embedding_endpoint', sa.Text()),
        sa.Column('embedding_key_encrypted', sa.Text()),
        sa.Column('is_default', sa.Boolean(), server_default='false'),
        sa.Column('config_metadata', postgresql.JSONB()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('NOW()'), onupdate=sa.text('NOW()'))
    )
    
    # Create indexes for llm_configurations
    op.create_index('ix_llm_configurations_user_id', 'llm_configurations', ['user_id'])


def downgrade() -> None:
    # Drop tables in reverse order of creation
    op.drop_index('ix_llm_configurations_user_id', 'llm_configurations')
    op.drop_table('llm_configurations')
    
    op.drop_index('ix_reports_user_id', 'reports')
    op.drop_table('reports')
    
    op.drop_index('ix_query_history_user_id', 'query_history')
    op.drop_table('query_history')
    
    op.drop_index('ix_attachments_email_id', 'attachments')
    op.drop_index('ix_attachments_user_id', 'attachments')
    op.drop_table('attachments')
    
    op.drop_index('ix_emails_received_date', 'emails')
    op.drop_index('ix_emails_connection_id', 'emails')
    op.drop_index('ix_emails_user_id', 'emails')
    op.drop_table('emails')
    
    op.drop_index('ix_email_connections_user_id', 'email_connections')
    op.drop_table('email_connections')
    
    op.drop_table('users')
