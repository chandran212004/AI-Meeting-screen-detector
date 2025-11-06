@echo off
echo Starting Video Analysis Backend...
cd backend
call venv\Scripts\activate
echo Starting FastAPI server...
start "FastAPI Server" cmd /k "uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo Starting Celery worker...
start "Celery Worker" cmd /k "celery -A celery_app worker --loglevel=info"
echo Backend services started!
echo FastAPI: http://localhost:8000
echo API Docs: http://localhost:8000/docs
pause
