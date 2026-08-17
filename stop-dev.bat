@echo off
REM Stop PostgreSQL container

echo Stopping PostgreSQL container...
docker compose down
echo.
echo PostgreSQL stopped.
echo.
pause
