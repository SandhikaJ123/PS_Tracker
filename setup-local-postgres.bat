@echo off
REM Setup local PostgreSQL database (no Docker)

echo ===================================================
echo    Setting up Local PostgreSQL Database
echo ===================================================
echo.

REM Check if psql is available
where psql >nul 2>&1
if errorlevel 1 (
    echo ERROR: PostgreSQL psql command not found!
    echo Please ensure PostgreSQL is installed and added to PATH.
    echo.
    echo Add PostgreSQL bin folder to PATH:
    echo Example: C:\Program Files\PostgreSQL\16\bin
    pause
    exit /b 1
)

echo PostgreSQL found!
echo.

REM Get PostgreSQL superuser password
set /p PGPASSWORD="Enter PostgreSQL superuser (postgres) password: "
echo.

REM Create database and user
echo Creating database and user...
psql -U postgres -c "CREATE DATABASE consumption_db;" 2>nul
psql -U postgres -c "CREATE USER consumption_user WITH PASSWORD 'consumption_pass';" 2>nul
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE consumption_db TO consumption_user;" 2>nul
psql -U postgres -d consumption_db -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";" 2>nul
psql -U postgres -d consumption_db -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;" 2>nul
psql -U postgres -d consumption_db -c "GRANT ALL ON SCHEMA public TO consumption_user;" 2>nul

echo.
echo Database setup complete!
echo.
echo Connection details:
echo   Database: consumption_db
echo   User:     consumption_user
echo   Password: consumption_pass
echo   Host:     localhost
echo   Port:     5432
echo.

REM Update backend .env
echo Updating backend .env file...
cd backend
(
echo # Database - Local PostgreSQL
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
echo Setup complete! Next steps:
echo.
echo 1. Run migrations:    run-migrations-local.bat
echo 2. Start backend:     start-backend.bat
echo 3. Start frontend:    start-frontend.bat
echo ===================================================
echo.
pause
