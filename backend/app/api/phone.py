"""Phone API routes."""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.phone import (
    CallRequest,
    CallResponse,
    SMSRequest,
    SMSResponse,
    CallHistoryResponse,
    PhoneNumberRequest,
    PhoneNumberResponse,
    VerificationRequest,
)
from app.services.phone import PhoneService


router = APIRouter(prefix="/phone", tags=["Phone"])


@router.post("/call", response_model=CallResponse)
async def make_call(
    request: CallRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Make a phone call."""
    phone_service = PhoneService(db)

    if request.interactive:
        result = await phone_service.make_call_interactive(
            user=current_user,
            to_number=request.to_number,
            from_number=request.from_number,
        )
    else:
        result = await phone_service.make_call(
            user=current_user,
            to_number=request.to_number,
            from_number=request.from_number,
            message=request.message,
            record=request.record,
            timeout=request.timeout,
        )

    return result


@router.post("/sms", response_model=SMSResponse)
async def send_sms(
    request: SMSRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send an SMS message."""
    phone_service = PhoneService(db)
    result = await phone_service.send_sms(
        user=current_user,
        to_number=request.to_number,
        body=request.body,
        from_number=request.from_number,
    )
    return result


@router.get("/calls", response_model=CallHistoryResponse)
async def get_call_history(
    limit: int = Query(20, le=100),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get call history."""
    phone_service = PhoneService(db)
    calls = await phone_service.get_call_history(
        user=current_user,
        limit=limit,
        status_filter=status,
    )
    return {"calls": calls, "count": len(calls)}


@router.get("/calls/{call_sid}/recording")
async def get_recording(
    call_sid: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get call recording and transcription."""
    phone_service = PhoneService(db)
    result = await phone_service.get_recording(
        user=current_user,
        call_sid=call_sid,
    )
    return result


@router.post("/numbers", response_model=PhoneNumberResponse)
async def add_phone_number(
    request: PhoneNumberRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a phone number."""
    phone_service = PhoneService(db)
    phone = await phone_service.add_phone_number(
        user=current_user,
        number=request.number,
        label=request.label,
        is_primary=request.is_primary,
    )
    return {
        "id": str(phone.id),
        "number": phone.number,
        "label": phone.label,
        "is_primary": phone.is_primary,
        "is_verified": phone.is_verified,
    }


@router.get("/numbers", response_model=List[PhoneNumberResponse])
async def list_phone_numbers(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List user's phone numbers."""
    phone_service = PhoneService(db)
    phones = await phone_service.list_phone_numbers(current_user)
    return phones


@router.post("/numbers/{number}/verify/send")
async def send_verification(
    number: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Send verification code to phone number."""
    phone_service = PhoneService(db)
    success = await phone_service.send_verification_code(current_user, number)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to send verification code")
    return {"message": "Verification code sent"}


@router.post("/numbers/{number}/verify")
async def verify_phone_number(
    number: str,
    request: VerificationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify phone number with code."""
    phone_service = PhoneService(db)
    success = await phone_service.verify_phone_number(current_user, number, request.code)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid or expired verification code")
    return {"message": "Phone number verified"}


# --- Twilio Webhooks ---

@router.post("/webhook/voice")
async def voice_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle incoming voice call webhook."""
    phone_service = PhoneService(db)
    form_data = await request.form()
    twiml = await phone_service.handle_voice_webhook(dict(form_data))
    return Response(content=twiml, media_type="application/xml")


@router.post("/webhook/process")
async def process_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Process speech input from call."""
    phone_service = PhoneService(db)
    form_data = await request.form()
    twiml = await phone_service.handle_process_webhook(dict(form_data))
    return Response(content=twiml, media_type="application/xml")


@router.post("/webhook/status")
async def status_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle call status updates."""
    phone_service = PhoneService(db)
    form_data = await request.form()
    await phone_service.handle_status_webhook(dict(form_data))
    return Response(content="", status_code=200)


@router.post("/webhook/recording")
async def recording_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Handle recording completion."""
    phone_service = PhoneService(db)
    form_data = await request.form()
    await phone_service.handle_recording_webhook(dict(form_data))
    return Response(content="", status_code=200)