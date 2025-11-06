@echo off
echo Starting Video Analysis Backend (Minimal Mode - No PyTorch/Whisper)...
cd backend
call venv\Scripts\activate
echo Starting FastAPI server in minimal mode...
start "FastAPI Minimal Server" cmd /k "uvicorn minimal_main:app --reload --host 0.0.0.0 --port 8000"
echo Backend started in minimal mode!
echo FastAPI: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo Note: Screen detection only - No audio transcription (PyTorch issue)
pause
