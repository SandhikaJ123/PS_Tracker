@echo off
REM Consumption Tracker - Docker Commands Script (Windows)
REM Run this after Docker Desktop is started

echo ===================================================
echo    Consumption Tracker - Docker Setup Commands
echo ===================================================
echo.

REM Check if Docker is running
echo Step 1: Checking Docker status...
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running!
    echo Please start Docker Desktop and run this script again.
    pause
    exit /b 1
)
echo OK: Docker is running
echo.

REM Start services
echo Step 2: Starting all services (PostgreSQL + Backend + Frontend)...
docker compose up -d
echo.

REM Wait for services to be ready
echo Step 3: Waiting for services to start (15 seconds)...
timeout /t 15 /nobreak >nul
echo.

REM Check services status
echo Step 4: Checking services status...
docker compose ps
echo.

REM Generate migration from models
echo Step 5: Generating initial database migration from models...
docker compose exec backend alembic revision --autogenerate -m "initial schema"
echo.

REM Apply migration
echo Step 6: Applying migration to database...
docker compose exec backend alembic upgrade head
echo.

REM Verify tables created
echo Step 7: Verifying tables were created...
docker compose exec postgres psql -U consumption_user -d consumption_db -c "\dt"
echo.

REM Show migration history
echo Step 8: Showing migration history...
docker compose exec backend alembic current
echo.

echo ===================================================
echo    Setup Complete!
echo ===================================================
echo.
echo Services are now running:
echo   - Frontend:  http://localhost:5173
echo   - Backend:   http://localhost:8000
echo   - API Docs:  http://localhost:8000/docs
echo.
echo Useful commands:
echo   docker compose logs -f          # View all logs
echo   docker compose logs -f backend  # View backend logs
echo   docker compose down             # Stop services
echo   docker compose restart          # Restart services
echo.
pause
