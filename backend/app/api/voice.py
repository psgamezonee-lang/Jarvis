"""Voice API routes."""
import io
import base64
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.services.voice import VoiceService


router = APIRouter(prefix="/voice", tags=["Voice"])


@router.post("/stt")
async def speech_to_text(
    file: UploadFile = File(...),
    model: str = Form("whisper-1"),
    language: str = Form("en"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Convert speech to text."""
    voice_service = VoiceService(db)

    # Read audio file
    audio_data = await file.read()

    try:
        result = await voice_service.speech_to_text(audio_data, model, language)
        return {"text": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@router.post("/tts")
async def text_to_speech(
    text: str = Form(...),
    voice_id: str = Form("pNInz6obpgDQGcFmaJgB"),
    model: str = Form("eleven_monolingual_v1"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Convert text to speech."""
    voice_service = VoiceService(db)

    try:
        audio_data = await voice_service.text_to_speech(text, voice_id, model)

        # Return as base64 encoded audio
        audio_b64 = base64.b64encode(audio_data).decode()
        return {
            "audio": audio_b64,
            "format": "mp3",
            "content_type": "audio/mpeg",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS failed: {str(e)}")


@router.websocket("/ws")
async def voice_websocket(
    websocket: WebSocket,
    db: AsyncSession = Depends(get_db),
):
    """WebSocket for real-time voice chat."""
    await websocket.accept()

    # Get token from query params
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    # Validate token and get user
    from app.core.security import decode_token
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        result = await db.execute(
            __import__("sqlalchemy").select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            await websocket.close(code=4002, reason="Invalid user")
            return
    except Exception:
        await websocket.close(code=4003, reason="Invalid token")
        return

    voice_service = VoiceService(db)

    try:
        while True:
            # Receive audio data
            data = await websocket.receive_bytes()

            # Process audio (STT)
            transcript = await voice_service.speech_to_text(data)

            if transcript:
                # Send transcript back
                await websocket.send_json({"type": "transcript", "text": transcript})

                # TODO: Process through chat service and get response
                # For now, echo back
                await websocket.send_json({"type": "response", "text": f"You said: {transcript}"})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"type": "error", "message": str(e)})
    finally:
        await websocket.close()