"""Voice schemas."""
from typing import Optional
from pydantic import BaseModel, Field


class STTRequest(BaseModel):
    """Speech to text request."""
    model: str = "whisper-1"
    language: str = "en"


class STTResponse(BaseModel):
    """Speech to text response."""
    text: str
    language: Optional[str] = None
    duration: Optional[float] = None


class TTSRequest(BaseModel):
    """Text to speech request."""
    text: str
    voice_id: str = "pNInz6obpgDQGcFmaJgB"
    model: str = "eleven_monolingual_v1"


class TTSResponse(BaseModel):
    """Text to speech response."""
    audio: str  # base64 encoded
    format: str = "mp3"
    content_type: str = "audio/mpeg"


class VoiceSettingsRequest(BaseModel):
    """Voice settings request."""
    wake_word: str = "hey jarvis"
    voice_id: str = "pNInz6obpgDQGcFmaJgB"
    speech_rate: float = Field(default=1.0, ge=0.5, le=2.0)
    speech_pitch: float = Field(default=1.0, ge=0.5, le=2.0)
    auto_play: bool = True


class VoiceSettingsResponse(BaseModel):
    """Voice settings response."""
    wake_word: str
    voice_id: str
    speech_rate: float
    speech_pitch: float
    auto_play: bool