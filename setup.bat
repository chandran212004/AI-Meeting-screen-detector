@echo off
echo Setting up Video Analysis System...

echo.
echo 1. Setting up Python backend...
cd backend
python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
cd ..

echo.
echo 2. Setting up React frontend...
cd frontend
call npm install
cd ..

echo.
echo 3. Creating required directories...
mkdir backend\jobs 2>nul
mkdir backend\uploads 2>nul
mkdir backend\uploads\videos 2>nul
mkdir backend\uploads\screenshots 2>nul

echo.
echo Setup complete!
echo.
echo Next steps:
echo 1. Start Redis server: redis-server
echo 2. Run start-backend.bat to start the backend services
echo 3. Run start-frontend.bat to start the frontend
echo.
echo Or follow the manual instructions in README.md
pause
