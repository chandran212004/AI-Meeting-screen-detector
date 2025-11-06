@echo off
echo Starting Video Analysis Backend (Sync Mode - No Redis Required)...
cd backend
call venv\Scripts\activate
echo Starting FastAPI server in synchronous mode...
start "FastAPI Sync Server" cmd /k "uvicorn sync_main:app --reload --host 0.0.0.0 --port 8000"
echo Backend started in sync mode!
echo FastAPI: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo Note: This version processes videos synchronously (no background tasks)
pause
