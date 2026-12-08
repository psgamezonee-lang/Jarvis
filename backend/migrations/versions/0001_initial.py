"""Initial migration - create all tables

Revision ID: 0001
Revises: 
Create Date: 2024-01-15 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types
    user_role = postgresql.ENUM('user', 'admin', name='user_role', create_type=True)
    user_role.create(op.get_bind(), checkfirst=True)

    message_role = postgresql.ENUM('user', 'assistant', 'system', 'tool', name='message_role', create_type=True)
    message_role.create(op.get_bind(), checkfirst=True)

    call_direction = postgresql.ENUM('inbound', 'outbound', name='call_direction', create_type=True)
    call_direction.create(op.get_bind(), checkfirst=True)

    call_status = postgresql.ENUM('initiated', 'ringing', 'in-progress', 'completed', 'failed', 'busy', 'no-answer', 'canceled', name='call_status', create_type=True)
    call_status.create(op.get_bind(), checkfirst=True)

    # Users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=True),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('avatar_url', sa.Text, nullable=True),
        sa.Column('role', user_role, default='user', nullable=False),
        sa.Column('is_active', sa.Boolean, default=True, nullable=False),
        sa.Column('is_verified', sa.Boolean, default=False, nullable=False),
        sa.Column('google_id', sa.String(255), unique=True, index=True, nullable=True),
        sa.Column('google_access_token', sa.Text, nullable=True),
        sa.Column('google_refresh_token', sa.Text, nullable=True),
        sa.Column('google_token_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('preferences', postgresql.JSONB, default={}, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_users_email_active', 'users', ['email', 'is_active'])

    # Gmail accounts table
    op.create_table(
        'gmail_accounts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('access_token', sa.Text, nullable=False),
        sa.Column('refresh_token', sa.Text, nullable=True),
        sa.Column('token_expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('scopes', postgresql.JSONB, default=[], nullable=False),
        sa.Column('is_primary', sa.Boolean, default=False, nullable=False),
        sa.Column('is_active', sa.Boolean, default=True, nullable=False),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_history_id', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_gmail_accounts_user_email', 'gmail_accounts', ['user_id', 'email'], unique=True)

    # Phone numbers table
    op.create_table(
        'phone_numbers',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('number', sa.String(20), nullable=False),
        sa.Column('label', sa.String(100), nullable=True),
        sa.Column('is_primary', sa.Boolean, default=False, nullable=False),
        sa.Column('is_verified', sa.Boolean, default=False, nullable=False),
        sa.Column('verification_code', sa.String(10), nullable=True),
        sa.Column('verification_expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_phone_numbers_user_number', 'phone_numbers', ['user_id', 'number'], unique=True)

    # Conversations table
    op.create_table(
        'conversations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(500), nullable=True),
        sa.Column('model', sa.String(100), default='gpt-4-turbo-preview', nullable=False),
        sa.Column('system_prompt', sa.Text, nullable=True),
        sa.Column('temperature', sa.Float, default=0.7, nullable=False),
        sa.Column('max_tokens', sa.Integer, nullable=True),
        sa.Column('metadata_json', postgresql.JSONB, default={}, nullable=False),
        sa.Column('is_archived', sa.Boolean, default=False, nullable=False),
        sa.Column('is_pinned', sa.Boolean, default=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_conversations_user_updated', 'conversations', ['user_id', 'updated_at'])
    op.create_index('ix_conversations_user_archived', 'conversations', ['user_id', 'is_archived'])

    # Messages table
    op.create_table(
        'messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('conversation_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role', message_role, nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('content_type', sa.String(50), default='text', nullable=False),
        sa.Column('tool_calls', postgresql.JSONB, nullable=True),
        sa.Column('tool_call_id', sa.String(100), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB, default={}, nullable=False),
        sa.Column('tokens_used', sa.Integer, nullable=True),
        sa.Column('model', sa.String(100), nullable=True),
        sa.Column('is_error', sa.Boolean, default=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_messages_conversation_created', 'messages', ['conversation_id', 'created_at'])

    # Memories table
    op.create_table(
        'memories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('conversation_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('conversations.id', ondelete='SET NULL'), nullable=True),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('memory_type', sa.String(50), nullable=False),
        sa.Column('importance', sa.Float, default=0.5, nullable=False),
        sa.Column('embedding', postgresql.JSONB, nullable=True),
        sa.Column('metadata_json', postgresql.JSONB, default={}, nullable=False),
        sa.Column('source', sa.String(50), default='conversation', nullable=False),
        sa.Column('tags', postgresql.JSONB, default=[], nullable=False),
        sa.Column('is_active', sa.Boolean, default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('last_accessed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('access_count', sa.Integer, default=0, nullable=False),
    )
    op.create_index('ix_memories_user_type', 'memories', ['user_id', 'memory_type'])
    op.create_index('ix_memories_user_active', 'memories', ['user_id', 'is_active'])
    op.create_index('ix_memories_importance', 'memories', ['importance'])

    # Calls table
    op.create_table(
        'calls',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('phone_number_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('phone_numbers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('twilio_call_sid', sa.String(100), unique=True, index=True, nullable=True),
        sa.Column('direction', call_direction, nullable=False),
        sa.Column('status', call_status, default='initiated', nullable=False),
        sa.Column('from_number', sa.String(20), nullable=False),
        sa.Column('to_number', sa.String(20), nullable=False),
        sa.Column('duration', sa.Integer, nullable=True),
        sa.Column('price', sa.Float, nullable=True),
        sa.Column('price_unit', sa.String(10), nullable=True),
        sa.Column('recording_url', sa.Text, nullable=True),
        sa.Column('recording_sid', sa.String(100), nullable=True),
        sa.Column('recording_duration', sa.Integer, nullable=True),
        sa.Column('transcription_text', sa.Text, nullable=True),
        sa.Column('transcription_status', sa.String(50), nullable=True),
        sa.Column('metadata_json', postgresql.JSONB, default={}, nullable=False),
        sa.Column('error_code', sa.String(50), nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('answered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_calls_phone_status', 'calls', ['phone_number_id', 'status'])
    op.create_index('ix_calls_twilio_sid', 'calls', ['twilio_call_sid'])
    op.create_index('ix_calls_created', 'calls', ['created_at'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('calls')
    op.drop_table('memories')
    op.drop_table('messages')
    op.drop_table('conversations')
    op.drop_table('phone_numbers')
    op.drop_table('gmail_accounts')
    op.drop_table('users')

    # Drop enum types
    postgresql.ENUM(name='call_status').drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name='call_direction').drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name='message_role').drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name='user_role').drop(op.get_bind(), checkfirst=True)
