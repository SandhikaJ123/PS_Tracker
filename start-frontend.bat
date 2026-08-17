@echo off
REM Start frontend locally

cd frontend

echo Installing dependencies (first time only)...
call npm install
echo.

echo Starting Vite dev server...
echo Access at: http://localhost:5173
echo.
echo Press Ctrl+C to stop
echo.

call npm run dev
