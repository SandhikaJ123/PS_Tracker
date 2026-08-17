@echo off
REM Local Development Setup - Windows
REM Runs PostgreSQL in Docker, Backend and Frontend locally

echo ===================================================
echo    Consumption Tracker - Local Development Mode
echo ===================================================
echo.

REM Check Docker is running
echo Checking Docker status...
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker Desktop is not running!
    echo Please start Docker Desktop first.
    pause
    exit /b 1
)
echo OK: Docker is running
echo.

REM Start PostgreSQL only
echo Starting PostgreSQL database in Docker...
docker compose up -d postgres
echo.

REM Wait for PostgreSQL to be ready
echo Waiting for PostgreSQL to initialize (10 seconds)...
timeout /t 10 /nobreak >nul
echo.

REM Update backend .env for local development
echo Updating backend .env for local connection...
cd backend
(
echo # Database - Local connection to Docker PostgreSQL
echo DATABASE_URL=postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db
echo.
echo # Authentication
echo AUTH_MODE=dev
echo SECRET_KEY=dev-secret-key-change-in-production
echo.
echo # CORS
echo CORS_ORIGINS=http://localhost:5173,http://localhost:3000
echo.
echo # Storage
echo STORAGE_PATH=./storage
) > .env
cd ..
echo.

echo ===================================================
echo PostgreSQL is running in Docker
echo Backend and Frontend will run locally
echo ===================================================
echo.
echo Next steps:
echo.
echo 1. Run migrations:
echo    cd backend
echo    venv\Scripts\activate
echo    alembic upgrade head
echo.
echo 2. Start backend (in a new terminal):
echo    cd backend
echo    venv\Scripts\activate
echo    uvicorn app.main:app --reload
echo.
echo 3. Start frontend (in another new terminal):
echo    cd frontend
echo    npm install
echo    npm run dev
echo.
echo Then access:
echo   - Frontend: http://localhost:5173
echo   - Backend:  http://localhost:8000
echo   - API Docs: http://localhost:8000/docs
echo.
pause
