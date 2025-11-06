# Video Analysis System

A complete web application that automatically detects screen changes in videos and synchronizes them with speech transcription.

## Features

- **Screen Change Detection**: Automatically detects unique screen changes using SSIM analysis
- **Speech Transcription**: Transcribes audio using OpenAI Whisper with precise timestamps
- **Synchronization**: Links transcription segments to corresponding screen displays
- **Interactive Timeline**: Web interface showing screens with synchronized transcripts
- **Background Processing**: Handles video processing asynchronously with Celery

## Tech Stack

### Backend
- FastAPI for REST API
- OpenCV for video processing
- Whisper for speech-to-text
- scikit-image for SSIM screen detection
- Celery with Redis for background tasks

### Frontend
- React 18 with hooks
- Tailwind CSS for styling
- Axios for API communication

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+
- Redis server

### 1. Install Redis

**Windows:**
```bash
# Using Chocolatey
choco install redis-64

# Or download from: https://github.com/microsoftarchive/redis/releases
```

**macOS:**
```bash
brew install redis
```

**Linux:**
```bash
sudo apt-get install redis-server
```

### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env
```

### 3. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install
```

### 4. Running the Application

**Start Redis:**
```bash
redis-server
```

**Start Backend (Terminal 1):**
```bash
cd backend
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Start Celery Worker (Terminal 2):**
```bash
cd backend
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux
celery -A celery_app worker --loglevel=info
```

**Start Frontend (Terminal 3):**
```bash
cd frontend
npm start
```

The application will be available at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## API Endpoints

### Upload Video
```
POST /api/upload-video
Content-Type: multipart/form-data
```

### Check Job Status
```
GET /api/job/{job_id}/status
```

### Get Results
```
GET /api/job/{job_id}/results
```

### Delete Job
```
DELETE /api/job/{job_id}
```

## Environment Variables

Create a `.env` file in the backend directory:

```env
REDIS_URL=redis://localhost:6379/0
UPLOAD_FOLDER=uploads/videos
SCREENSHOT_FOLDER=uploads/screenshots
JOBS_FOLDER=jobs
MAX_FILE_SIZE=524288000
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## Folder Structure

```
MEET_SCR_CHANGE_DETECT/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── celery_app.py        # Celery configuration
│   ├── video_processor.py   # Video processing logic
│   ├── models.py            # Pydantic models
│   ├── requirements.txt     # Python dependencies
│   ├── .env.example         # Environment template
│   ├── jobs/                # Job metadata JSON files
│   └── uploads/
│       ├── videos/          # Uploaded video files
│       └── screenshots/     # Generated screenshots
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API services
│   │   └── App.js           # Main App component
│   ├── public/
│   ├── package.json         # Node dependencies
│   └── tailwind.config.js   # Tailwind configuration
└── README.md
```

## Troubleshooting

### Common Issues

**Redis Connection Error:**
- Ensure Redis server is running: `redis-server`
- Check Redis connection: `redis-cli ping`

**Video Processing Fails:**
- Check video codec compatibility (H.264 recommended)
- Ensure sufficient disk space for screenshots
- Verify video file is not corrupted

**Upload Timeout:**
- Large files may take time to upload
- Check network connection
- Verify MAX_FILE_SIZE setting

**Celery Worker Not Processing:**
- Ensure Redis is running
- Check Celery worker logs for errors
- Restart Celery worker if needed

### Performance Tips

- Use H.264 encoded MP4 files for best compatibility
- Keep video files under 500MB for optimal processing
- Ensure sufficient RAM for video processing (4GB+ recommended)
- Use SSD storage for faster file I/O

## Development

### Adding New Features

1. Backend changes go in `backend/` directory
2. Frontend changes go in `frontend/src/` directory
3. Update requirements.txt/package.json for new dependencies
4. Add tests in respective test directories

### Testing Different Video Types

Test with various scenarios:
- Presentation slides with clear transitions
- Screen recordings with UI changes
- Meeting recordings with multiple speakers
- Videos with no audio (visual-only)
- Short clips (< 1 minute)
- Long recordings (> 30 minutes)
