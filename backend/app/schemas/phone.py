"""Phone schemas."""
from typing import List, Optional
from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime


class CallRequest(BaseModel):
    """Make call request."""
    to_number: str = Field(..., description="Destination phone number in E.164 format")
    from_number: Optional[str] = Field(None, description="Caller ID (verified Twilio number)")
    message: Optional[str] = Field(None, description="Text message to speak (TTS)")
    record: bool = True
    timeout: int = 30
    interactive: bool = False


class CallResponse(BaseModel):
    """Call response."""
    call_sid: str
    status: str
    to: str
    from_: str = Field(alias="from")
    direction: str


class SMSRequest(BaseModel):
    """Send SMS request."""
    to_number: str = Field(..., description="Destination phone number in E.164 format")
    body: str
    from_number: Optional[str] = None


class SMSResponse(BaseModel):
    """SMS response."""
    message_sid: str
    status: str
    to: str
    from_: str = Field(alias="from")


class CallHistoryItem(BaseModel):
    """Call history item."""
    id: UUID
    twilio_call_sid: Optional[str]
    direction: str
    status: str
    from_number: str
    to_number: str
    duration: Optional[int]
    price: Optional[float]
    price_unit: Optional[str]
    started_at: Optional[datetime]
    answered_at: Optional[datetime]
    ended_at: Optional[datetime]
    has_recording: bool
    has_transcription: bool


class CallHistoryResponse(BaseModel):
    """Call history response."""
    calls: List[CallHistoryItem]
    count: int


class PhoneNumberRequest(BaseModel):
    """Add phone number request."""
    number: str = Field(..., description="Phone number in E.164 format")
    label: Optional[str] = None
    is_primary: bool = False


class PhoneNumberResponse(BaseModel):
    """Phone number response."""
    id: UUID
    number: str
    label: Optional[str]
    is_primary: bool
    is_verified: bool


class VerificationRequest(BaseModel):
    """Verify phone number request."""
    code: str = Field(..., min_length=6, max_length=6)