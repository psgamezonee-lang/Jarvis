"""Phone service for Twilio integration."""
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from uuid import UUID

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.config import settings
from app.models.user import User, PhoneNumber
from app.models.phone import Call, CallDirection, CallStatus


class PhoneService:
    """Service for phone operations via Twilio."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.client = None
        if settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN:
            self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

    def _get_twilio_client(self) -> Client:
        """Get Twilio client."""
        if not self.client:
            raise ValueError("Twilio not configured. Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN")
        return self.client

    async def _get_phone_number(self, user: User, number: Optional[str] = None) -> PhoneNumber:
        """Get phone number for user."""
        if number:
            result = await self.db.execute(
                select(PhoneNumber).where(
                    PhoneNumber.user_id == user.id,
                    PhoneNumber.number == number,
                )
            )
        else:
            result = await self.db.execute(
                select(PhoneNumber).where(
                    PhoneNumber.user_id == user.id,
                    PhoneNumber.is_primary == True,
                )
            )
        phone = result.scalar_one_or_none()
        if not phone:
            raise ValueError("No phone number found")
        return phone

    # --- Call Operations ---

    async def make_call(
        self,
        user: User,
        to_number: str,
        from_number: Optional[str] = None,
        message: Optional[str] = None,
        record: bool = True,
        timeout: int = 30,
    ) -> Dict[str, Any]:
        """Make an outbound phone call."""
        client = self._get_twilio_client()

        # Get from number (user's Twilio number)
        if not from_number:
            from_number = settings.TWILIO_PHONE_NUMBER
        if not from_number:
            raise ValueError("No from_number provided and TWILIO_PHONE_NUMBER not set")

        try:
            # Build TwiML for the call
            if message:
                # Automated call with TTS message
                twiml = f'<Response><Say voice="alice">{message}</Say></Response>'
            else:
                # Connect to a webhook for interactive call
                webhook_url = f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/voice"
                twiml = f'<Response><Dial record="record-from-answer" recordingStatusCallback="{webhook_url}/recording"></Dial></Response>'

            call = client.calls.create(
                to=to_number,
                from_=from_number,
                twiml=twiml,
                record=record,
                timeout=timeout,
                status_callback=f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/status",
                status_callback_event=["initiated", "ringing", "answered", "completed"],
            )

            # Save call record
            phone_number = await self._get_phone_number(user, from_number)
            call_record = Call(
                phone_number_id=phone_number.id,
                twilio_call_sid=call.sid,
                direction=CallDirection.OUTBOUND,
                status=CallStatus(call.status),
                from_number=from_number,
                to_number=to_number,
                metadata_={"message": message, "record": record},
            )
            self.db.add(call_record)
            await self.db.flush()

            return {
                "call_sid": call.sid,
                "status": call.status,
                "to": to_number,
                "from": from_number,
                "direction": "outbound",
            }

        except TwilioRestException as e:
            raise Exception(f"Twilio error: {e.msg}")

    async def make_call_interactive(
        self,
        user: User,
        to_number: str,
        from_number: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Make an interactive call that connects to JARVIS voice."""
        client = self._get_twilio_client()

        if not from_number:
            from_number = settings.TWILIO_PHONE_NUMBER

        try:
            # Webhook URL that will handle the voice interaction
            voice_url = f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/voice"

            call = client.calls.create(
                to=to_number,
                from_=from_number,
                url=voice_url,
                record=True,
                status_callback=f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/status",
                status_callback_event=["initiated", "ringing", "answered", "completed"],
            )

            phone_number = await self._get_phone_number(user, from_number)
            call_record = Call(
                phone_number_id=phone_number.id,
                twilio_call_sid=call.sid,
                direction=CallDirection.OUTBOUND,
                status=CallStatus(call.status),
                from_number=from_number,
                to_number=to_number,
                metadata_={"interactive": True},
            )
            self.db.add(call_record)
            await self.db.flush()

            return {
                "call_sid": call.sid,
                "status": call.status,
                "to": to_number,
                "from": from_number,
            }

        except TwilioRestException as e:
            raise Exception(f"Twilio error: {e.msg}")

    async def send_sms(
        self,
        user: User,
        to_number: str,
        body: str,
        from_number: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send an SMS message."""
        client = self._get_twilio_client()

        if not from_number:
            from_number = settings.TWILIO_PHONE_NUMBER
        if not from_number:
            raise ValueError("No from_number provided")

        try:
            message = client.messages.create(
                body=body,
                from_=from_number,
                to=to_number,
            )

            return {
                "message_sid": message.sid,
                "status": message.status,
                "to": to_number,
                "from": from_number,
            }

        except TwilioRestException as e:
            raise Exception(f"Twilio error: {e.msg}")

    # --- Call History ---

    async def get_call_history(
        self,
        user: User,
        limit: int = 20,
        status_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get call history for user."""
        # Get user's phone numbers
        result = await self.db.execute(
            select(PhoneNumber).where(PhoneNumber.user_id == user.id)
        )
        phone_numbers = list(result.scalars().all())
        phone_ids = [p.id for p in phone_numbers]

        if not phone_ids:
            return []

        query = select(Call).where(Call.phone_number_id.in_(phone_ids))

        if status_filter:
            query = query.where(Call.status == status_filter)

        query = query.order_by(desc(Call.created_at)).limit(limit)
        result = await self.db.execute(query)
        calls = list(result.scalars().all())

        return [
            {
                "id": str(c.id),
                "twilio_call_sid": c.twilio_call_sid,
                "direction": c.direction.value,
                "status": c.status.value,
                "from_number": c.from_number,
                "to_number": c.to_number,
                "duration": c.duration,
                "price": c.price,
                "price_unit": c.price_unit,
                "started_at": c.started_at.isoformat() if c.started_at else None,
                "answered_at": c.answered_at.isoformat() if c.answered_at else None,
                "ended_at": c.ended_at.isoformat() if c.ended_at else None,
                "has_recording": bool(c.recording_url),
                "has_transcription": bool(c.transcription_text),
            }
            for c in calls
        ]

    async def get_recording(
        self,
        user: User,
        call_sid: str,
    ) -> Dict[str, Any]:
        """Get call recording and transcription."""
        client = self._get_twilio_client()

        try:
            # Get call record from DB
            result = await self.db.execute(
                select(Call).where(Call.twilio_call_sid == call_sid)
            )
            call = result.scalar_one_or_none()

            if not call:
                raise ValueError("Call not found")

            # Get recordings from Twilio
            recordings = client.recordings.list(call_sid=call_sid)

            recording_data = []
            for rec in recordings:
                recording_data.append({
                    "sid": rec.sid,
                    "duration": rec.duration,
                    "status": rec.status,
                    "url": f"https://api.twilio.com{rec.uri.replace('.json', '.mp3')}",
                    "date_created": rec.date_created.isoformat() if rec.date_created else None,
                })

            # Get transcription if available
            transcriptions = client.transcriptions.list(recording_sid=recordings[0].sid) if recordings else []
            transcription_text = transcriptions[0].transcription_text if transcriptions else None

            return {
                "call_sid": call_sid,
                "recordings": recording_data,
                "transcription": transcription_text,
            }

        except TwilioRestException as e:
            raise Exception(f"Twilio error: {e.msg}")

    # --- Webhook Handlers ---

    async def handle_voice_webhook(self, request_data: Dict[str, Any]) -> str:
        """Handle incoming voice webhook - return TwiML."""
        from twilio.twiml.voice_response import VoiceResponse, Gather, Say

        response = VoiceResponse()

        # Get call SID
        call_sid = request_data.get("CallSid")
        from_number = request_data.get("From")
        to_number = request_data.get("To")

        # Check if this is an interactive JARVIS call
        if request_data.get("Direction") == "inbound":
            # Inbound call - greet and listen
            gather = Gather(
                input="speech",
                action=f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/process",
                method="POST",
                speech_timeout="auto",
                language="en-US",
                enhanced=True,
            )
            gather.say(
                "Hello, this is JARVIS. How may I assist you?",
                voice="alice",
                language="en-GB",
            )
            response.append(gather)

            # Fallback if no speech detected
            response.say(
                "I didn't catch that. Please try again later.",
                voice="alice",
                language="en-GB",
            )
            response.hangup()

        return str(response)

    async def handle_process_webhook(self, request_data: Dict[str, Any]) -> str:
        """Process speech input from call."""
        from twilio.twiml.voice_response import VoiceResponse, Gather, Say

        response = VoiceResponse()

        speech_result = request_data.get("SpeechResult", "")
        confidence = request_data.get("Confidence", 0)
        call_sid = request_data.get("CallSid")

        if speech_result and confidence > 0.5:
            # TODO: Process through JARVIS chat service
            # For now, echo back
            response.say(
                f"You said: {speech_result}. I'm processing your request.",
                voice="alice",
                language="en-GB",
            )

            # Continue listening
            gather = Gather(
                input="speech",
                action=f"{settings.TWILIO_WEBHOOK_BASE_URL}/phone/webhook/process",
                method="POST",
                speech_timeout="auto",
                language="en-US",
                enhanced=True,
            )
            gather.say("Is there anything else?", voice="alice", language="en-GB")
            response.append(gather)
        else:
            response.say(
                "I didn't understand. Please try again.",
                voice="alice",
                language="en-GB",
            )
            response.hangup()

        return str(response)

    async def handle_status_webhook(self, request_data: Dict[str, Any]) -> None:
        """Handle call status updates."""
        call_sid = request_data.get("CallSid")
        call_status = request_data.get("CallStatus")
        call_duration = request_data.get("CallDuration")
        recording_url = request_data.get("RecordingUrl")

        # Update call record
        result = await self.db.execute(
            select(Call).where(Call.twilio_call_sid == call_sid)
        )
        call = result.scalar_one_or_none()

        if call:
            call.status = CallStatus(call_status)
            if call_duration:
                call.duration = int(call_duration)
            if recording_url:
                call.recording_url = recording_url

            if call_status in ["completed", "failed", "busy", "no-answer", "canceled"]:
                call.ended_at = datetime.now(timezone.utc)
                if call_status == "completed" and call.answered_at:
                    call.duration = int((call.ended_at - call.answered_at).total_seconds())

            await self.db.flush()

    async def handle_recording_webhook(self, request_data: Dict[str, Any]) -> None:
        """Handle recording completion."""
        call_sid = request_data.get("CallSid")
        recording_sid = request_data.get("RecordingSid")
        recording_url = request_data.get("RecordingUrl")
        recording_duration = request_data.get("RecordingDuration")

        result = await self.db.execute(
            select(Call).where(Call.twilio_call_sid == call_sid)
        )
        call = result.scalar_one_or_none()

        if call:
            call.recording_sid = recording_sid
            call.recording_url = recording_url
            call.recording_duration = int(recording_duration) if recording_duration else None
            await self.db.flush()

    # --- Phone Number Management ---

    async def add_phone_number(
        self,
        user: User,
        number: str,
        label: Optional[str] = None,
        is_primary: bool = False,
    ) -> PhoneNumber:
        """Add a phone number for the user."""
        # Check if already exists
        result = await self.db.execute(
            select(PhoneNumber).where(
                PhoneNumber.user_id == user.id,
                PhoneNumber.number == number,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise ValueError("Phone number already registered")

        # If this is primary, unset others
        if is_primary:
            result = await self.db.execute(
                select(PhoneNumber).where(
                    PhoneNumber.user_id == user.id,
                    PhoneNumber.is_primary == True,
                )
            )
            for p in result.scalars().all():
                p.is_primary = False

        phone = PhoneNumber(
            user_id=user.id,
            number=number,
            label=label,
            is_primary=is_primary,
            is_verified=False,
        )
        self.db.add(phone)
        await self.db.flush()
        return phone

    async def verify_phone_number(
        self,
        user: User,
        number: str,
        code: str,
    ) -> bool:
        """Verify a phone number with code."""
        result = await self.db.execute(
            select(PhoneNumber).where(
                PhoneNumber.user_id == user.id,
                PhoneNumber.number == number,
            )
        )
        phone = result.scalar_one_or_none()

        if not phone:
            return False

        if phone.verification_code == code and phone.verification_expires_at > datetime.now(timezone.utc):
            phone.is_verified = True
            phone.verification_code = None
            phone.verification_expires_at = None
            await self.db.flush()
            return True

        return False

    async def send_verification_code(
        self,
        user: User,
        number: str,
    ) -> bool:
        """Send verification code to phone number."""
        import random

        code = str(random.randint(100000, 999999))
        expires_at = datetime.now(timezone.utc) + __import__("datetime").timedelta(minutes=10)

        result = await self.db.execute(
            select(PhoneNumber).where(
                PhoneNumber.user_id == user.id,
                PhoneNumber.number == number,
            )
        )
        phone = result.scalar_one_or_none()

        if not phone:
            return False

        phone.verification_code = code
        phone.verification_expires_at = expires_at
        await self.db.flush()

        # Send SMS with code
        try:
            await self.send_sms(
                user=user,
                to_number=number,
                body=f"Your JARVIS verification code is: {code}",
            )
            return True
        except Exception:
            return False

    async def list_phone_numbers(self, user: User) -> List[Dict[str, Any]]:
        """List user's phone numbers."""
        result = await self.db.execute(
            select(PhoneNumber).where(PhoneNumber.user_id == user.id)
        )
        phones = list(result.scalars().all())

        return [
            {
                "id": str(p.id),
                "number": p.number,
                "label": p.label,
                "is_primary": p.is_primary,
                "is_verified": p.is_verified,
            }
            for p in phones
        ]
