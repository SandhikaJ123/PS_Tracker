@echo off
REM Stop PostgreSQL container

echo Stopping PostgreSQL...
docker compose down
echo.
echo PostgreSQL stopped.
pause
