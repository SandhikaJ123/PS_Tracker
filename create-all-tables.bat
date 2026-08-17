@echo off
setlocal
set PGBIN=C:\Program Files\PostgreSQL\18\bin
set PGUSER=consumption_user
set PGDATABASE=consumption_db
set PGHOST=localhost
set PGPORT=5432

echo ========================================
echo   Creating All Database Tables
echo ========================================
echo.
echo This will create all tables in Windows PostgreSQL
echo Database: %PGDATABASE%
echo User: %PGUSER%
echo.

cd /d "%~dp0backend"

echo Applying schema...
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
echo Verifying tables...
"%PGBIN%\psql.exe" -U %PGUSER% -d %PGDATABASE% -c "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"

echo.
pause
