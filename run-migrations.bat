@echo off
REM Run database migrations (PostgreSQL in Docker)

cd backend

echo ===================================================
echo    Running Database Migrations
echo ===================================================
echo.

REM Generate migration
echo Step 1: Generating migration from models...
call venv\Scripts\activate.bat && alembic revision --autogenerate -m "initial schema"
if errorlevel 1 (
    echo.
    echo ERROR: Failed to generate migration!
    echo Make sure PostgreSQL is running: start-dev.bat
    pause
    exit /b 1
)
echo.

REM Apply migration
echo Step 2: Applying migration to database...
call venv\Scripts\activate.bat && alembic upgrade head
if errorlevel 1 (
    echo.
    echo ERROR: Failed to apply migration!
    echo Make sure PostgreSQL is running: start-dev.bat
    pause
    exit /b 1
)
echo.

REM Show created tables
echo Step 3: Verifying tables created...
docker compose exec -T postgres psql -U consumption_user -d consumption_db -c "\dt"
echo.

echo ===================================================
echo Migration complete! Tables created successfully.
echo ===================================================
echo.
pause
