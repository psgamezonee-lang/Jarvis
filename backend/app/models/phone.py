"""Phone call models."""
from datetime import datetime, timezone
from uuid import uuid4
from typing import Optional, List, Dict, Any
from enum import Enum as PyEnum

from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    Integer,
    Boolean,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CallDirection(str, PyEnum):
    """Call direction."""
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallStatus(str, PyEnum):
    """Call status."""
    INITIATED = "initiated"
    RINGING = "ringing"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BUSY = "busy"
    NO_ANSWER = "no-answer"
    CANCELED = "canceled"


class Call(Base):
    """Phone call model."""
    __tablename__ = "calls"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    phone_number_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("phone_numbers.id", ondelete="CASCADE"),
        nullable=False,
    )
    twilio_call_sid: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True, nullable=True)
    direction: Mapped[CallDirection] = mapped_column(
        SQLEnum(CallDirection, name="call_direction", create_type=True),
        nullable=False,
    )
    status: Mapped[CallStatus] = mapped_column(
        SQLEnum(CallStatus, name="call_status", create_type=True),
        default=CallStatus.INITIATED,
        nullable=False,
    )
    from_number: Mapped[str] = mapped_column(String(20), nullable=False)
    to_number: Mapped[str] = mapped_column(String(20), nullable=False)
    duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # seconds
    price: Mapped[Optional[float]] = mapped_column(nullable=True)
    price_unit: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Recording
    recording_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recording_sid: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    recording_duration: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Transcription
    transcription_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    transcription_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Metadata
    metadata_: Mapped[Dict[str, Any]] = mapped_column("metadata_json", JSON, default=dict, nullable=False)
    error_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    phone_number: Mapped["PhoneNumber"] = relationship("PhoneNumber", back_populates="calls")

    __table_args__ = (
        Index("ix_calls_phone_status", "phone_number_id", "status"),
        Index("ix_calls_twilio_sid", "twilio_call_sid"),
        Index("ix_calls_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Call(id={self.id}, sid={self.twilio_call_sid}, status={self.status})>"

