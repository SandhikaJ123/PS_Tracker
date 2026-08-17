@echo off
setlocal
set PGBIN=C:\Program Files\PostgreSQL\18\bin
set PGHOST=localhost
set PGPORT=5432

echo ========================================
echo   Migrating to Windows PostgreSQL
echo ========================================
echo.

echo Step 1: Creating database and user...
echo Please enter your PostgreSQL superuser (postgres) password when prompted.
echo.
"%PGBIN%\psql.exe" -U postgres -f setup-windows-postgres.sql
if errorlevel 1 (
    echo ERROR: Failed to create database/user
    pause
    exit /b 1
)

echo.
echo Step 2: Importing data from Docker backup...
echo.
"%PGBIN%\psql.exe" -U consumption_user -d consumption_db -f backup_docker_db.sql
if errorlevel 1 (
    echo ERROR: Failed to import data
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Migration Complete!
echo ========================================
echo.
echo Database: consumption_db
echo User: consumption_user
echo Host: localhost
echo Port: 5432
echo.
echo Your .env file should use:
echo DATABASE_URL=postgresql://consumption_user:consumption_pass@localhost:5432/consumption_db
echo.

pause
