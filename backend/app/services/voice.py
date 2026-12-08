"""Voice service for STT and TTS."""
import io
import base64
import tempfile
import os
from typing import Optional

import openai
import httpx
from elevenlabs import generate, set_api_key
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


class VoiceService:
    """Service for voice operations (STT/TTS)."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.whisper_model = None
        self._init_whisper()

    def _init_whisper(self):
        """Initialize Whisper model for local STT."""
        try:
            import whisper
            self.whisper_model = whisper.load_model(settings.WHISPER_MODEL, device=settings.WHISPER_DEVICE)
        except Exception:
            self.whisper_model = None

    async def speech_to_text(
        self,
        audio_data: bytes,
        model: str = "whisper-1",
        language: str = "en",
    ) -> str:
        """Convert speech to text using OpenAI Whisper or local model."""
        # Try OpenAI API first if key available
        if settings.OPENAI_API_KEY and model.startswith("whisper"):
            try:
                client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

                # Create a file-like object
                audio_file = io.BytesIO(audio_data)
                audio_file.name = "audio.webm"

                response = await client.audio.transcriptions.create(
                    model=model,
                    file=audio_file,
                    language=language,
                )
                return response.text
            except Exception:
                pass

        # Fallback to local Whisper
        if self.whisper_model:
            try:
                # Save to temp file
                with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
                    tmp.write(audio_data)
                    tmp_path = tmp.name

                # Transcribe
                result = self.whisper_model.transcribe(tmp_path, language=language)

                # Clean up
                os.unlink(tmp_path)

                return result["text"]
            except Exception:
                pass

        raise ValueError("No STT service available. Configure OPENAI_API_KEY or install whisper.")

    async def text_to_speech(
        self,
        text: str,
        voice_id: str = "pNInz6obpgDQGcFmaJgB",
        model: str = "eleven_monolingual_v1",
    ) -> bytes:
        """Convert text to speech using ElevenLabs."""
        if not settings.ELEVENLABS_API_KEY:
            raise ValueError("ElevenLabs API key not configured")

        try:
            set_api_key(settings.ELEVENLABS_API_KEY)

            audio = generate(
                text=text,
                voice=voice_id,
                model=model,
            )

            return audio
        except Exception as e:
            raise ValueError(f"TTS failed: {str(e)}")

    async def text_to_speech_openai(
        self,
        text: str,
        voice: str = "alloy",
        model: str = "tts-1",
    ) -> bytes:
        """Convert text to speech using OpenAI TTS."""
        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured")

        try:
            client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

            response = await client.audio.speech.create(
                model=model,
                voice=voice,
                input=text,
            )

            return response.content
        except Exception as e:
            raise ValueError(f"OpenAI TTS failed: {str(e)}")