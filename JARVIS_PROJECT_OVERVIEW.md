# JARVIS - Multi-Platform AI Assistant

## Project Overview
A movie-accurate JARVIS-inspired AI assistant with:
- **Multi-platform**: Desktop (Electron), Web (PWA), Mobile (React Native)
- **Voice**: In-app voice chat (WebRTC) + Phone calls (Twilio)
- **Gmail**: Full control via Google API (read, send, manage, organize)
- **AI Core**: LLM-powered with tool/function calling for actions
- **Real-time**: WebSocket for live updates across devices

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        JARVIS ECOSYSTEM                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  Desktop     │  │    Web       │  │   Mobile     │          │
│  │  (Electron)  │  │   (PWA)      │  │  (React      │          │
│  │              │  │              │  │   Native)    │          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                 │                 │                   │
│         └─────────────────┼─────────────────┘                   │
│                           ▼                                     │
│              ┌────────────────────────┐                         │
│              │   API Gateway / Load   │                         │
│              │   Balancer (nginx)     │                         │
│              └───────────┬────────────┘                         │
│                          ▼                                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    FASTAPI BACKEND                        │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────────────┐  │  │
│  │  │  Auth   │ │  Chat   │ │ Voice   │ │   Gmail        │  │  │
│  │  │ Service │ │ Service │ │ Service │ │   Service      │  │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └────────────────┘  │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌────────────────┐  │  │
│  │  │  Tools  │ │  Memory │ │ Phone   │ │  System        │  │  │
│  │  │ Engine  │ │ Manager │ │ (Twilio)│ │  Control       │  │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                          │                                      │
│         ┌────────────────┼────────────────┐                    │
│         ▼                ▼                ▼                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │ PostgreSQL  │  │   Redis     │  │  Vector DB  │            │
│  │  (Primary)  │  │  (Cache/    │  │  (Memory/   │            │
│  │             │  │   Sessions) │  │   Embeddings)│            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology | Reason |
|-------|------------|--------|
| Backend | FastAPI (Python 3.11+) | Async, great for AI/ML, WebSocket support |
| Frontend | React 18 + TypeScript + Vite | Modern, PWA-ready, great DX |
| Desktop | Electron 28+ | Native desktop features, tray, hotkeys |
| Mobile | React Native (Expo) | Cross-platform, shares React code |
| Database | PostgreSQL + pgvector | Relational + vector embeddings |
| Cache | Redis | Sessions, pub/sub, rate limiting |
| Auth | OAuth2 (Google) + JWT | Secure, standard |
| Voice (In-app) | WebRTC + Web Audio API | Low-latency, browser-native |
| Voice (Phone) | Twilio Voice | PSTN calling, recordings |
| AI/LLM | OpenAI/Anthropic + Local (Ollama) | Flexible, privacy options |
| Gmail | Google APIs (Gmail API) | Official, full access |
| Deployment | Docker + Docker Compose | Containerized, scalable |

## Core Capabilities

### 1. Conversational AI
- Natural language understanding
- Context-aware responses
- Multi-turn conversations
- Personality: JARVIS (professional, witty, loyal)

### 2. Voice Interface
- Wake word detection ("Hey JARVIS")
- Speech-to-text (Whisper/local)
- Text-to-speech (ElevenLabs/Edge TTS)
- Real-time voice chat
- Phone call integration

### 3. Gmail Integration
- OAuth2 authentication
- Read/search/summarize emails
- Send/reply/forward
- Labels, filters, archive
- Smart categorization

### 4. System Control (Desktop)
- File operations
- App launching
- System info
- Screenshots
- Window management

### 5. Memory & Learning
- Long-term memory (vector DB)
- Conversation history
- User preferences
- Context retention

### 6. Proactive Features
- Email summaries (scheduled)
- Calendar integration
- Reminders/alarms
- News/weather briefings

## Project Structure

```
jarvis/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/               # API routes
│   │   ├── core/              # Config, security, database
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   │   ├── auth.py
│   │   │   ├── chat.py
│   │   │   ├── voice.py
│   │   │   ├── gmail.py
│   │   │   ├── phone.py
│   │   │   ├── tools.py
│   │   │   ├── memory.py
│   │   │   └── system.py
│   │   ├── utils/             # Helpers
│   │   └── main.py            # Entry point
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                   # React + TypeScript
│   ├── src/
│   │   ├── components/        # Reusable UI components
│   │   ├── pages/             # Page components
│   │   ├── hooks/             # Custom React hooks
│   │   ├── services/          # API clients
│   │   ├── stores/            # State management (Zustand)
│   │   ├── styles/            # CSS/Tailwind
│   │   ├── utils/             # Helpers
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── public/
│   ├── package.json
│   └── Dockerfile
│
├── desktop/                    # Electron app
│   ├── main/                  # Main process
│   ├── preload/               # Preload scripts
│   ├── renderer/              # Renderer (uses frontend build)
│   ├── package.json
│   └── forge.config.js
│
├── mobile/                     # React Native (Expo)
│   ├── app/                   # Expo Router pages
│   ├── components/
│   ├── hooks/
│   ├── services/
│   ├── package.json
│   └── app.json
│
├── docker-compose.yml
├── .env.example
├── README.md
└── docs/
    ├── architecture.md
    ├── api.md
    ├── deployment.md
    └── development.md
```

## Key Features Implementation Plan

### Phase 1: Foundation (Week 1-2)
- [ ] Project setup, Docker, CI/CD
- [ ] Database models, migrations
- [ ] Auth system (Google OAuth + JWT)
- [ ] Basic chat API with LLM integration
- [ ] React frontend with chat UI

### Phase 2: Voice & Gmail (Week 3-4)
- [ ] WebRTC voice chat implementation
- [ ] STT/TTS integration (Whisper + ElevenLabs)
- [ ] Gmail OAuth + API service
- [ ] Email reading, sending, management
- [ ] Wake word detection

### Phase 3: Phone & Desktop (Week 5-6)
- [ ] Twilio integration for phone calls
- [ ] Electron desktop app
- [ ] System tray, global hotkeys
- [ ] Native notifications
- [ ] System control tools

### Phase 4: Memory & Polish (Week 7-8)
- [ ] Vector memory system
- [ ] Mobile app (React Native)
- [ ] Proactive features
- [ ] Testing, optimization
- [ ] Documentation

## Environment Variables

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/jarvis
REDIS_URL=redis://localhost:6379/0

# Auth
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback

# AI/LLM
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key
OLLAMA_BASE_URL=http://localhost:11434

# Voice
ELEVENLABS_API_KEY=your-elevenlabs-key
WHISPER_MODEL=base

# Phone (Twilio)
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=+1xxx-xxx-xxxx

# Frontend
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000

# Desktop
ELECTRON_START_URL=http://localhost:5173
```

## API Endpoints (Planned)

### Auth
- `POST /auth/google` - Initiate Google OAuth
- `GET /auth/google/callback` - OAuth callback
- `POST /auth/refresh` - Refresh access token
- `GET /auth/me` - Get current user

### Chat
- `POST /chat/message` - Send message, get response
- `GET /chat/history` - Get conversation history
- `DELETE /chat/history` - Clear history
- `WS /chat/ws` - WebSocket for real-time chat

### Voice
- `POST /voice/stt` - Speech to text
- `POST /voice/tts` - Text to speech
- `WS /voice/ws` - Real-time voice WebSocket

### Gmail
- `GET /gmail/emails` - List emails (with filters)
- `GET /gmail/emails/{id}` - Get email details
- `POST /gmail/emails` - Send email
- `POST /gmail/emails/{id}/reply` - Reply to email
- `PATCH /gmail/emails/{id}` - Modify email (label, archive, etc.)
- `GET /gmail/labels` - List labels
- `POST /gmail/labels` - Create label

### Phone
- `POST /phone/call` - Initiate outbound call
- `POST /phone/webhook` - Twilio webhook handler
- `GET /phone/calls` - Call history
- `GET /phone/recordings` - Call recordings

### Tools/System
- `POST /tools/execute` - Execute tool/function
- `GET /tools/list` - List available tools
- `GET /system/info` - System information
- `POST /system/command` - Execute system command

## Development Commands

```bash
# Start all services
docker-compose up -d

# Backend only
cd backend && poetry install && poetry run uvicorn app.main:app --reload

# Frontend only
cd frontend && npm install && npm run dev

# Desktop (Electron)
cd desktop && npm install && npm run dev

# Mobile (Expo)
cd mobile && npm install && npx expo start

# Database migrations
cd backend && alembic upgrade head

# Tests
cd backend && pytest
cd frontend && npm test
```

## Security Considerations

- All API communication over HTTPS/WSS in production
- JWT tokens with short expiry + refresh tokens
- Google OAuth with minimal scopes
- Rate limiting on all endpoints
- Input validation/sanitization
- Encrypted storage for sensitive data
- Audit logging for sensitive actions

## Future Enhancements

- [ ] Home automation (Home Assistant/Matter)
- [ ] Computer vision (screen analysis)
- [ ] Code generation/execution sandbox
- [ ] Multi-user support
- [ ] Plugin/extension system
- [ ] Offline mode with local LLM
- [ ] AR/VR interface