"""Chat schemas."""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, AliasChoices
from uuid import UUID
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    """Message role."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ConversationCreate(BaseModel):
    """Create conversation request."""
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None


class ConversationUpdate(BaseModel):
    """Update conversation request."""
    title: Optional[str] = None
    system_prompt: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0, le=2)
    max_tokens: Optional[int] = Field(None, gt=0)
    is_archived: Optional[bool] = None
    is_pinned: Optional[bool] = None


class ConversationResponse(BaseModel):
    """Conversation response."""
    id: UUID
    user_id: UUID
    title: Optional[str]
    model: str
    system_prompt: Optional[str]
    temperature: float
    max_tokens: Optional[int]
    metadata: Dict[str, Any] = Field(validation_alias=AliasChoices("metadata_", "metadata"))
    is_archived: bool
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime]
    messages: Optional[List["MessageResponse"]] = None

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    """Create message request."""
    content: str
    role: MessageRole = MessageRole.USER
    metadata: Optional[Dict[str, Any]] = None


class MessageResponse(BaseModel):
    """Message response."""
    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    content_type: str
    tool_calls: Optional[List[Dict[str, Any]]]
    tool_call_id: Optional[str]
    metadata: Dict[str, Any] = Field(validation_alias=AliasChoices("metadata_", "metadata"))
    tokens_used: Optional[int]
    model: Optional[str]
    is_error: bool
    created_at: datetime

    class Config:
        from_attributes = True


class StreamMessageRequest(BaseModel):
    """Stream message request."""
    content: str

ConversationResponse.model_rebuild()

