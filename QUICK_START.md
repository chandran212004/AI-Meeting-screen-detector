# 🚀 Quick Start Guide

## Prerequisites
- Python 3.8+ installed
- Node.js 16+ installed  
- Redis server installed

## 1. Install Redis

### Windows (using Chocolatey)
```bash
choco install redis-64
```

### Windows (manual download)
Download from: https://github.com/microsoftarchive/redis/releases

### macOS
```bash
brew install redis
```

### Linux (Ubuntu/Debian)
```bash
sudo apt-get install redis-server
```

## 2. Automated Setup (Recommended)

```bash
# Clone or download the project
cd MEET_SCR_CHANGE_DETECT

# Run automated setup
setup.bat

# Start Redis server
redis-server

# Start backend services (in new terminal)
start-backend.bat

# Start frontend (in new terminal)  
start-frontend.bat
```

## 3. Manual Setup (Alternative)

### Backend Setup
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux  
source venv/bin/activate

pip install -r requirements.txt
```

### Frontend Setup
```bash
cd frontend
npm install
```

### Start Services
```bash
# Terminal 1: Redis
redis-server

# Terminal 2: FastAPI Backend
cd backend
venv\Scripts\activate  # Windows
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 3: Celery Worker
cd backend  
venv\Scripts\activate  # Windows
celery -A celery_app worker --loglevel=info

# Terminal 4: React Frontend
cd frontend
npm start
```

## 4. Test the System

### Verify Services
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Frontend: http://localhost:3000

### Run API Tests
```bash
cd backend
python test_api.py
```

### Upload Test Video
1. Open http://localhost:3000
2. Drag & drop or select a video file (MP4, AVI, MOV, MKV)
3. Click "Start Analysis"
4. Monitor processing status
5. View results timeline when complete

## 5. Troubleshooting

### Redis Connection Issues
```bash
# Test Redis connection
redis-cli ping
# Should return: PONG
```

### Backend Issues
- Check if all Python packages installed: `pip list`
- Verify .env file exists in backend folder
- Check logs in terminal for error messages

### Frontend Issues  
- Delete node_modules and reinstall: `rm -rf node_modules && npm install`
- Check if backend is running on port 8000
- Verify CORS is properly configured

### Video Processing Issues
- Ensure video file is not corrupted
- Check supported formats: MP4 (H.264), AVI, MOV, MKV
- Verify sufficient disk space for screenshots
- Monitor Celery worker logs for errors

## 6. What to Expect

### Processing Times
- **Short video (1-5 min)**: 1-3 minutes
- **Medium video (10-20 min)**: 5-10 minutes  
- **Long video (30+ min)**: 15-30 minutes

### Results
- Screenshots of each unique screen/slide
- Complete speech transcription with timestamps
- Synchronized timeline showing what was said for each screen
- Interactive interface to explore results

## 7. Example Use Cases

### Meeting Analysis
Upload recorded meeting → Get slides with corresponding discussion

### Tutorial Analysis  
Upload screen recording → Get step-by-step breakdown with narration

### Presentation Analysis
Upload recorded presentation → Get slides with speaker content

## 8. Next Steps

- Read `PROJECT_OVERVIEW.md` for detailed architecture
- Check `README.md` for comprehensive documentation
- Explore API endpoints at http://localhost:8000/docs
- Customize configuration in `backend/.env`

## 🎉 You're Ready!

The system is now running and ready to analyze your videos. Start by uploading a test video to see the magic happen!
