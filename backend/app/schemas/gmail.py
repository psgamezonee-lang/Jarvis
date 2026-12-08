"""Gmail schemas."""
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID


class EmailHeaders(BaseModel):
    """Email headers."""
    from_: str = Field(alias="from")
    to: str
    cc: Optional[str] = None
    subject: str
    date: str
    message_id: Optional[str] = None
    in_reply_to: Optional[str] = None
    references: Optional[str] = None


class EmailResponse(BaseModel):
    """Email response."""
    id: str
    thread_id: Optional[str]
    label_ids: List[str]
    snippet: str
    history_id: Optional[str]
    internal_date: Optional[str]
    headers: EmailHeaders
    body: str
    size_estimate: int


class EmailListResponse(BaseModel):
    """Email list response."""
    emails: List[EmailResponse]
    count: int


class SendEmailRequest(BaseModel):
    """Send email request."""
    to: EmailStr
    subject: str
    body: str
    cc: Optional[EmailStr] = None
    bcc: Optional[EmailStr] = None
    reply_to_id: Optional[str] = None
    attachments: Optional[List[str]] = None


class ReplyEmailRequest(BaseModel):
    """Reply email request."""
    body: str
    reply_all: bool = False


class ModifyEmailRequest(BaseModel):
    """Modify email request."""
    add_labels: Optional[List[str]] = None
    remove_labels: Optional[List[str]] = None


class LabelResponse(BaseModel):
    """Label response."""
    id: str
    name: str
    type: str
    messages_total: int
    messages_unread: int
    threads_total: int
    threads_unread: int


class CreateLabelRequest(BaseModel):
    """Create label request."""
    name: str
    label_list_visibility: str = "labelShow"
    message_list_visibility: str = "show"