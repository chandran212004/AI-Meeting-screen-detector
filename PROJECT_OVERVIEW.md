# Video Analysis System - Project Overview

## 🎯 What This System Does

This is a complete web application that automatically analyzes videos to:

1. **Detect Screen Changes**: Uses computer vision (OpenCV + SSIM) to identify when the screen content changes significantly
2. **Transcribe Speech**: Uses OpenAI Whisper to convert speech to text with precise timestamps
3. **Synchronize Content**: Links what was said to which screen was being displayed
4. **Present Results**: Shows an interactive timeline with screenshots and synchronized transcripts

## 🏗️ Architecture

### Backend (FastAPI + Celery)
- **FastAPI**: REST API server handling uploads and serving results
- **Celery**: Background task processor for video analysis
- **Redis**: Message broker for Celery tasks
- **OpenCV**: Video frame extraction and processing
- **Whisper**: AI-powered speech recognition
- **SSIM**: Structural similarity for detecting screen changes

### Frontend (React)
- **React 18**: Modern UI with hooks and functional components
- **Tailwind CSS**: Utility-first styling framework
- **Axios**: HTTP client for API communication
- **React Router**: Client-side routing

### Data Storage
- **JSON Files**: Job metadata and results
- **Local Files**: Videos and generated screenshots
- **No Database**: Simple file-based storage

## 📁 Project Structure

```
MEET_SCR_CHANGE_DETECT/
├── 📁 backend/                 # Python FastAPI backend
│   ├── main.py                 # FastAPI app with API endpoints
│   ├── celery_app.py          # Celery configuration and tasks
│   ├── video_processor.py     # Core video analysis logic
│   ├── models.py              # Pydantic data models
│   ├── requirements.txt       # Python dependencies
│   ├── test_api.py            # API testing script
│   ├── .env                   # Environment configuration
│   ├── 📁 jobs/               # Job metadata JSON files
│   └── 📁 uploads/
│       ├── 📁 videos/         # Uploaded video files
│       └── 📁 screenshots/    # Generated screen captures
├── 📁 frontend/               # React frontend
│   ├── 📁 src/
│   │   ├── App.js             # Main React app component
│   │   ├── index.js           # React entry point
│   │   ├── 📁 components/
│   │   │   ├── UploadPage.js  # Video upload interface
│   │   │   ├── StatusPage.js  # Processing status display
│   │   │   └── Timeline.js    # Results timeline view
│   │   └── 📁 services/
│   │       └── api.js         # API service functions
│   ├── package.json           # Node.js dependencies
│   └── tailwind.config.js     # Tailwind CSS configuration
├── README.md                  # Detailed setup instructions
├── PROJECT_OVERVIEW.md        # This file
├── setup.bat                  # Automated setup script
├── start-backend.bat          # Backend startup script
└── start-frontend.bat         # Frontend startup script
```

## 🔄 How It Works

### 1. Video Upload
- User selects video file (MP4, AVI, MOV, MKV)
- Frontend validates file type and size
- File uploads to backend via multipart form
- Backend creates job record and queues processing task
- User gets job ID immediately (no waiting)

### 2. Background Processing
- Celery worker picks up the task
- **Frame Analysis**: Extract frames every 0.5 seconds
- **Screen Detection**: Compare frames using SSIM algorithm
- **Screenshot Capture**: Save images when screen changes detected
- **Audio Transcription**: Process entire video with Whisper
- **Synchronization**: Match transcript segments to screen timeframes

### 3. Results Display
- Frontend polls job status every 2 seconds
- When complete, displays interactive timeline
- Each screen shows screenshot + synchronized transcript
- Users can expand to see detailed transcript segments

## 🧠 Key Algorithms

### Screen Change Detection (SSIM)
```python
# Compare consecutive frames
ssim_score = ssim(previous_frame, current_frame)
if ssim_score < 0.85:  # Threshold for "different enough"
    # This is a new screen - capture screenshot
```

### Speech-to-Screen Synchronization
```python
# For each detected screen
screen_start = screen.timestamp
screen_end = next_screen.timestamp  # or video end

# Find transcripts that start during this screen
for transcript in all_transcripts:
    if screen_start <= transcript.start_time < screen_end:
        screen.transcripts.append(transcript)
```

## 🚀 Quick Start

### Option 1: Automated Setup (Windows)
```bash
# Run the setup script
setup.bat

# Start Redis (install separately)
redis-server

# Start backend services
start-backend.bat

# Start frontend
start-frontend.bat
```

### Option 2: Manual Setup
```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload &
celery -A celery_app worker --loglevel=info &

# Frontend
cd frontend
npm install
npm start
```

## 🎮 Usage Examples

### Meeting Analysis
- Upload recorded Zoom/Teams meeting
- System detects when slides change or screen sharing switches
- Transcribes all speech with timestamps
- Result: Timeline showing what was discussed for each slide/screen

### Tutorial Analysis
- Upload screen recording tutorial
- Detects UI changes, new windows, different applications
- Transcribes narration
- Result: Step-by-step breakdown with screenshots and instructions

### Presentation Analysis
- Upload recorded presentation
- Detects slide transitions
- Transcribes speaker content
- Result: Each slide with corresponding speech content

## 🔧 Configuration

### Environment Variables (.env)
```env
REDIS_URL=redis://localhost:6379/0          # Redis connection
UPLOAD_FOLDER=uploads/videos                # Video storage
SCREENSHOT_FOLDER=uploads/screenshots       # Screenshot storage
JOBS_FOLDER=jobs                           # Job metadata
MAX_FILE_SIZE=524288000                    # 500MB limit
```

### Tunable Parameters
- **SSIM Threshold**: `0.85` (lower = more sensitive to changes)
- **Frame Interval**: `0.5` seconds (how often to check for changes)
- **Whisper Model**: `base` (balance of speed vs accuracy)
- **Screenshot Quality**: `85%` JPEG compression
- **Polling Interval**: `2` seconds for status updates

## 🧪 Testing

### API Tests
```bash
cd backend
python test_api.py
```

### Manual Testing
1. Start all services
2. Open http://localhost:3000
3. Upload test video (try different types):
   - Presentation with slide changes
   - Screen recording with UI changes
   - Meeting with multiple speakers
   - Video with no audio (should still detect screens)

## 🔍 Troubleshooting

### Common Issues

**Redis Connection Error**
```bash
# Install Redis
choco install redis-64  # Windows
brew install redis      # macOS

# Start Redis
redis-server
```

**Video Processing Fails**
- Check video codec (H.264 recommended)
- Verify file isn't corrupted
- Ensure sufficient disk space
- Check Celery worker logs

**Frontend Build Errors**
- Delete node_modules and reinstall: `rm -rf node_modules && npm install`
- Check Node.js version (16+ required)
- Verify Tailwind CSS is properly configured

**Upload Timeout**
- Large files take time to upload
- Check network connection
- Increase MAX_FILE_SIZE if needed

## 📊 Performance Expectations

### Processing Time
- **5-minute video**: ~2-3 minutes processing
- **30-minute video**: ~8-12 minutes processing
- **Factors**: Video resolution, number of screen changes, audio quality

### Resource Usage
- **RAM**: 2-4GB during processing (Whisper model loading)
- **CPU**: High during video analysis
- **Storage**: ~10-20MB per minute of video (screenshots)

### Scalability
- Multiple Celery workers for parallel processing
- Redis handles job queuing efficiently
- File-based storage scales to thousands of jobs

## 🔮 Future Enhancements

### Potential Features
- **Database Integration**: PostgreSQL for better job management
- **Cloud Storage**: S3/Azure for video and screenshot storage
- **Advanced Analytics**: Speaker identification, sentiment analysis
- **Export Options**: PDF reports, subtitle files (SRT/VTT)
- **Real-time Processing**: WebSocket updates instead of polling
- **Multi-language**: Support for non-English videos
- **Video Preview**: Embedded video player with synchronized playback

### Architecture Improvements
- **Microservices**: Separate video processing and transcription services
- **Containerization**: Docker containers for easy deployment
- **Load Balancing**: Multiple API instances behind load balancer
- **Monitoring**: Prometheus metrics and Grafana dashboards
- **Authentication**: User accounts and job ownership

This system provides a solid foundation for video analysis and can be extended based on specific use cases and requirements.
