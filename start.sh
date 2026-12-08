#!/bin/bash
# JARVIS Startup Script
# Run this from the project root: ./start.sh

set -e

echo "🤖 Starting JARVIS AI Assistant..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating from template..."
    cp .env.example .env
    echo ""
    echo "📝 Please edit .env with your API keys:"
    echo "   - SECRET_KEY (generate: openssl rand -hex 32)"
    echo "   - GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET (Google OAuth)"
    echo "   - OPENAI_API_KEY or ANTHROPIC_API_KEY (at least one)"
    echo "   - ELEVENLABS_API_KEY (for voice)"
    echo "   - TWILIO_* (for phone calls, optional)"
    echo ""
    read -p "Press Enter after editing .env to continue..."
fi

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker Desktop."
    exit 1
fi

if ! docker info &> /dev/null; then
    echo "❌ Docker daemon not running. Start Docker Desktop first."
    exit 1
fi

echo "✅ Docker is running"
echo ""

# Start services
echo "🚀 Starting containers..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be healthy..."
sleep 5

# Run migrations
echo "📦 Running database migrations..."
docker-compose exec -T backend alembic upgrade head

echo ""
echo "✅ JARVIS is running!"
echo ""
echo "┌─────────────────────────────────────────────┐"
echo "│  🌐 Web App:      http://localhost:5173     │"
echo "│  📚 API Docs:     http://localhost:8000/docs│"
echo "│  ❤️  Health:       http://localhost:8000/health│"
echo "└─────────────────────────────────────────────┘"
echo ""
echo "📋 Next steps:"
echo "   1. Open http://localhost:5173 in your browser"
echo "   2. Click 'Continue with Google' to sign in"
echo "   3. Grant Gmail permissions when prompted"
echo "   4. Start talking to JARVIS!"
echo ""
echo "🛑 To stop: docker-compose down"
echo "📜 To view logs: docker-compose logs -f"