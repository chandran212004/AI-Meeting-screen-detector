@echo off
echo Starting Video Analysis Frontend...
cd frontend
echo Installing dependencies (if needed)...
call npm install
echo Starting React development server...
start "React Frontend" cmd /k "npm start"
echo Frontend started!
echo Frontend: http://localhost:3000
pause
