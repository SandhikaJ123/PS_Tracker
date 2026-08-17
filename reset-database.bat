@echo off
setlocal
set PGBIN=C:\Program Files\PostgreSQL\18\bin
set PGUSER=consumption_user
set PGDATABASE=consumption_db
set PGHOST=localhost
set PGPORT=5432

echo ========================================
echo   Reset Database - Drop and Recreate
echo ========================================
echo.
echo WARNING: This will DELETE ALL existing tables and data!
echo Database: %PGDATABASE%
echo User: %PGUSER%
echo.
pause

cd /d "%~dp0backend"

echo.
echo Step 1: Dropping all existing tables...
"%PGBIN%\psql.exe" -U %PGUSER% -d %PGDATABASE% -f drop_all_tables.sql

if errorlevel 1 (
    echo.
    echo ERROR: Failed to drop tables
    pause
    exit /b 1
)

echo.
echo Step 2: Creating all tables from schema...
"%PGBIN%\psql.exe" -U %PGUSER% -d %PGDATABASE% -f clean_schema.sql

if errorlevel 1 (
    echo.
    echo ERROR: Failed to create tables
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Success!
echo ========================================
echo.
echo Verifying tables created...
"%PGBIN%\psql.exe" -U %PGUSER% -d %PGDATABASE% -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"

echo.
echo Database reset complete!
pause
