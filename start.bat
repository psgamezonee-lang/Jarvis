@echo off
REM JARVIS Startup Script for Windows
REM Run this from the project root: start.bat

echo 🤖 Starting JARVIS AI Assistant...
echo.

REM Check if .env exists
if not exist .env (
    echo ⚠️  No .env file found. Creating from template...
    copy .env.example .env
    echo.
    echo 📝 Please edit .env with your API keys:
    echo    - SECRET_KEY (generate: openssl rand -hex 32)
    echo    - GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET (Google OAuth)
    echo    - OPENAI_API_KEY or ANTHROPIC_API_KEY (at least one)
    echo    - ELEVENLABS_API_KEY (for voice)
    echo    - TWILIO_* (for phone calls, optional)
    echo.
    pause
)

REM Check Docker
docker version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker not found. Please install Docker Desktop.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker daemon not running. Start Docker Desktop first.
    pause
    exit /b 1
)

echo ✅ Docker is running
echo.

REM Start services
echo 🚀 Starting containers...
docker-compose up -d

echo.
echo ⏳ Waiting for services to be healthy...
timeout /t 5 /nobreak >nul

REM Run migrations
echo 📦 Running database migrations...
docker-compose exec -T backend alembic upgrade head

echo.
echo ✅ JARVIS is running!
echo.
echo ┌─────────────────────────────────────────────┐
echo │  🌐 Web App:      http://localhost:5173     │
echo │  📚 API Docs:     http://localhost:8000/docs│
echo │  ❤️  Health:       http://localhost:8000/health│
echo └─────────────────────────────────────────────┘
echo.
echo 📋 Next steps:
echo    1. Open http://localhost:5173 in your browser
echo    2. Click 'Continue with Google' to sign in
echo    3. Grant Gmail permissions when prompted
echo    4. Start talking to JARVIS!
echo.
echo 🛑 To stop: docker-compose down
echo 📜 To view logs: docker-compose logs -f
echo.
pause