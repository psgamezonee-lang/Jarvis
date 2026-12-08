<<<<<<< HEAD
This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
=======
# JARVIS - Advanced AI Assistant

A movie-accurate JARVIS-inspired AI assistant with voice conversation, Gmail integration, phone calls, system control, and long-term memory.

## Features

### Core Capabilities
- **Natural Conversation** - Chat with JARVIS using multiple LLM providers (OpenAI, Anthropic, Ollama)
- **Voice Interface** - Real-time voice chat with wake word detection ("Hey JARVIS")
- **Phone Integration** - Make/receive calls and send SMS via Twilio
- **Gmail Management** - Full email control: read, send, organize, search, labels
- **System Control** - File operations, app launching, screenshots, process monitoring
- **Long-term Memory** - Vector-based memory storage with semantic recall
- **Multi-platform** - Web (PWA), Desktop (Electron), Mobile (React Native/Expo)

### JARVIS Personality
- Professional British-style communication
- Addresses user as "Sir" or preferred name
- Proactive assistance and suggestions
- Dry wit and occasional humor
- Unwavering loyalty and competence

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI (Python 3.11+) |
| Frontend | React 18 + TypeScript + Vite |
| Desktop | Electron 28+ |
| Mobile | React Native (Expo) |
| Database | PostgreSQL + pgvector |
| Cache | Redis |
| Auth | OAuth2 (Google) + JWT |
| Voice (In-app) | WebRTC + Web Audio API |
| Voice (Phone) | Twilio Voice |
| STT | OpenAI Whisper / Local Whisper |
| TTS | ElevenLabs / OpenAI TTS |
| LLM | OpenAI GPT-4 / Anthropic Claude / Ollama |

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+
- Python 3.11+ (for local development)
- PostgreSQL 16+ with pgvector
- Redis 7+

### Environment Setup

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Configure your API keys in `.env`:
```env
# Required
SECRET_KEY=your-super-secret-key
GOOGLE_CLIENT_ID=your-google-oauth-client-id
GOOGLE_CLIENT_SECRET=your-google-oauth-secret

# AI Providers (at least one)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://localhost:11434

# Voice
ELEVENLABS_API_KEY=your-elevenlabs-key

# Phone (Twilio)
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+15551234567
TWILIO_WEBHOOK_BASE_URL=https://your-domain.com
```

### Using Docker (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run migrations
docker-compose exec backend alembic upgrade head
```

### Local Development

#### Backend
```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

#### Desktop
```bash
cd desktop
npm install
npm run dev
```

#### Mobile
```bash
cd mobile
npm install
npx expo start
```

## API Documentation

Once running, visit:
- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Frontend**: http://localhost:5173

## Project Structure

```
jarvis/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Config, security, database
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic
│   ├── tests/
│   └── pyproject.toml
│
├── frontend/               # React + TypeScript
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Page components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── services/       # API clients
│   │   ├── stores/         # Zustand state management
│   │   └── styles/         # Tailwind CSS
│   └── package.json
│
├── desktop/                # Electron app
│   ├── main/               # Main process
│   ├── preload/            # Preload scripts
│   └── package.json
│
├── mobile/                 # React Native (Expo)
│   ├── app/                # Expo Router pages
│   └── package.json
│
├── docker-compose.yml
└── README.md
```

## Key API Endpoints

### Authentication
- `GET /api/v1/auth/google` - Initiate Google OAuth
- `GET /api/v1/auth/google/callback` - OAuth callback
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user

### Chat
- `POST /api/v1/chat/conversations` - Create conversation
- `GET /api/v1/chat/conversations` - List conversations
- `POST /api/v1/chat/conversations/{id}/messages` - Send message
- `POST /api/v1/chat/conversations/{id}/messages/stream` - Stream response
- `WS /api/v1/chat/ws/{id}` - WebSocket chat

### Gmail
- `GET /api/v1/gmail/emails` - List emails
- `GET /api/v1/gmail/emails/{id}` - Get email
- `POST /api/v1/gmail/emails` - Send email
- `POST /api/v1/gmail/emails/{id}/reply` - Reply to email
- `PATCH /api/v1/gmail/emails/{id}` - Modify labels

### Phone
- `POST /api/v1/phone/call` - Make call
- `POST /api/v1/phone/sms` - Send SMS
- `GET /api/v1/phone/calls` - Call history
- `GET /api/v1/phone/calls/{sid}/recording` - Get recording

### System
- `GET /api/v1/system/info` - System information
- `POST /api/v1/system/command` - Run command
- `POST /api/v1/system/file` - File operations
- `POST /api/v1/system/screenshot` - Take screenshot

### Memory
- `POST /api/v1/memory/store` - Store memory
- `GET /api/v1/memory/recall` - Recall memories
- `GET /api/v1/memory/stats` - Memory statistics

## Configuration

### Google OAuth Setup
1. Create project in Google Cloud Console
2. Enable Gmail API
3. Create OAuth 2.0 credentials
4. Add authorized redirect URI: `http://localhost:8000/api/v1/auth/google/callback`
5. Add scopes: Gmail read/send/modify, email, profile

### Twilio Setup
1. Create Twilio account
2. Buy a phone number
3. Configure webhook URLs:
   - Voice: `https://your-domain.com/api/v1/phone/webhook/voice`
   - Status: `https://your-domain.com/api/v1/phone/webhook/status`
   - Recording: `https://your-domain.com/api/v1/phone/webhook/recording`

### Voice Providers
- **ElevenLabs**: Best quality TTS, requires API key
- **OpenAI TTS**: Good quality, included with OpenAI key
- **Whisper (OpenAI)**: Cloud STT
- **Local Whisper**: Offline STT, runs on CPU/GPU

## Development

### Database Migrations
```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Running Tests
```bash
# Backend
cd backend && poetry run pytest

# Frontend
cd frontend && npm test
```

### Code Quality
```bash
# Backend
cd backend && poetry run black . && poetry run isort . && poetry run ruff .

# Frontend
cd frontend && npm run lint
```

## Deployment

### Production Checklist
- [ ] Set `ENVIRONMENT=production`
- [ ] Use strong `SECRET_KEY`
- [ ] Configure HTTPS/TLS certificates
- [ ] Set up PostgreSQL with connection pooling
- [ ] Configure Redis with persistence
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Configure log aggregation
- [ ] Set up backup strategy for database
- [ ] Configure rate limiting
- [ ] Set up CI/CD pipeline

### Docker Production
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- Inspired by JARVIS from Iron Man (Marvel)
- Built with FastAPI, React, Electron, and Expo
- Voice powered by ElevenLabs and OpenAI
- Icons by Lucide

---

**"Good morning, Sir. All systems nominal."** — JARVIS
>>>>>>> baa6798 (Frontend upgrades for Vercel - Chat, Gmail, Phone, System, Memory, Settings, Dashboard)
