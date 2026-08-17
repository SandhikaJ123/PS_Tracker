@echo off
echo.
echo ========================================
echo   Starting Backend via Docker
echo ========================================
echo.
echo This runs the backend in a Docker container to avoid
echo Windows authentication issues with PostgreSQL.
echo.
echo Backend will be available at: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo.

docker-compose up backend

pause
