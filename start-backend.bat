@echo off
REM Start backend locally

cd backend

echo Starting FastAPI backend...
echo Access at: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo.

call venv\Scripts\activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
