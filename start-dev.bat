@echo off
REM Start PostgreSQL in Docker for local development

echo ===================================================
echo    Starting PostgreSQL Database (Docker)
echo ===================================================
echo.

REM Check Docker is running
echo Checking Docker Desktop...
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker Desktop is not running!
    echo.
    echo Please start Docker Desktop and run this script again.
    pause
    exit /b 1
)
echo OK: Docker is running
echo.

REM Start PostgreSQL container only
echo Starting PostgreSQL container...
docker compose up -d postgres
echo.

REM Wait for PostgreSQL to initialize
echo Waiting for PostgreSQL to start (15 seconds)...
timeout /t 15 /nobreak
echo.

REM Check if container is running
echo Checking PostgreSQL status...
docker compose ps postgres
echo.

echo ===================================================
echo PostgreSQL is ready!
echo ===================================================
echo.
echo Database connection:
echo   Host:     localhost
echo   Port:     5432
echo   Database: consumption_db
echo   User:     consumption_user
echo   Password: consumption_pass
echo.
echo Next steps:
echo   1. Run migrations:  run-migrations.bat
echo   2. Start backend:   start-backend.bat
echo   3. Start frontend:  start-frontend.bat
echo.
pause
