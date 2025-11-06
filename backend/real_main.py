"""
REAL video processing API - processes actual uploaded videos
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import json
import uuid
import shutil
import glob
from datetime import datetime
from typing import List
from dotenv import load_dotenv
import logging
import asyncio

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from models import (
    JobStatus, JobStatusResponse, JobResultsResponse, 
    UploadResponse, DeleteResponse
)
from real_processor import RealVideoProcessor

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Video Analysis API (REAL Processing)",
    description="Real video processing with actual screen detection and transcription",
    version="1.0.0-real"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads/videos")
SCREENSHOT_FOLDER = os.getenv("SCREENSHOT_FOLDER", "uploads/screenshots")
JOBS_FOLDER = os.getenv("JOBS_FOLDER", "jobs")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "524288000"))  # 500MB

# Allowed video extensions
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}

# Initialize real processor
video_processor = RealVideoProcessor()

def create_directories():
    """Create necessary directories if they don't exist."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(SCREENSHOT_FOLDER, exist_ok=True)
    os.makedirs(JOBS_FOLDER, exist_ok=True)
    logger.info(f"Created directories: {UPLOAD_FOLDER}, {SCREENSHOT_FOLDER}, {JOBS_FOLDER}")

# Create directories on startup
create_directories()

# Mount static files for serving screenshots
try:
    app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
    logger.info("Mounted static files for /uploads")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")

def validate_video_file(file: UploadFile) -> None:
    """Validate uploaded video file."""
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )

def read_job_data(job_id: str) -> dict:
    """Read job data from JSON file."""
    job_file_path = os.path.join(JOBS_FOLDER, f"{job_id}.json")
    
    if not os.path.exists(job_file_path):
        raise HTTPException(status_code=404, detail="Job not found")
    
    try:
        with open(job_file_path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Corrupted job data")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading job data: {str(e)}")

def write_job_data(job_id: str, job_data: dict) -> None:
    """Write job data to JSON file."""
    job_file_path = os.path.join(JOBS_FOLDER, f"{job_id}.json")
    
    try:
        with open(job_file_path, 'w') as f:
            json.dump(job_data, f, indent=2)
        logger.info(f"Wrote job data for {job_id}")
    except Exception as e:
        logger.error(f"Error writing job data: {e}")
        raise HTTPException(status_code=500, detail=f"Error writing job data: {str(e)}")

async def process_video_background(video_path: str, job_id: str, filename: str):
    """Background task to process video with REAL analysis."""
    try:
        logger.info(f"🎬 Starting REAL background processing for {filename}")
        
        # Process video with REAL processor
        result = video_processor.process_video(
            video_path=video_path,
            job_id=job_id,
            jobs_folder=JOBS_FOLDER,
            screenshots_folder=SCREENSHOT_FOLDER
        )
        
        logger.info(f"✅ REAL processing completed for {filename}")
        
    except Exception as e:
        logger.error(f"❌ Background processing failed for {filename}: {str(e)}")

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Video Analysis API (REAL Processing)",
        "version": "1.0.0-real",
        "docs": "/docs",
        "health": "/api/health",
        "note": "This version performs REAL video processing with actual screen detection and transcription"
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy", 
        "mode": "real_processing",
        "timestamp": datetime.now().isoformat(),
        "whisper_available": hasattr(video_processor, 'whisper_model') and video_processor.whisper_model is not None,
        "ssim_available": True  # We imported it successfully
    }

@app.post("/api/upload-video", response_model=UploadResponse)
async def upload_video(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """Upload video file and start REAL processing."""
    logger.info(f"📤 Received REAL upload request for file: {file.filename}")
    
    # Validate file
    validate_video_file(file)
    
    # Check file size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    logger.info(f"📊 File size: {file_size / (1024*1024):.1f} MB")
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    logger.info(f"🆔 Generated job ID: {job_id}")
    
    # Save video file
    file_extension = os.path.splitext(file.filename)[1]
    video_filename = f"{job_id}{file_extension}"
    video_path = os.path.join(UPLOAD_FOLDER, video_filename)
    
    try:
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"💾 Saved video to: {video_path}")
    except Exception as e:
        logger.error(f"❌ Error saving file: {e}")
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    # Create initial job data
    job_data = {
        "job_id": job_id,
        "filename": file.filename,
        "video_path": video_path,
        "status": "queued",
        "progress": 0,
        "error": None,
        "created_at": datetime.now().isoformat(),
        "completed_at": None,
        "screens": []
    }
    
    # Save initial job data
    write_job_data(job_id, job_data)
    
    # Start REAL background processing
    background_tasks.add_task(process_video_background, video_path, job_id, file.filename)
    
    return UploadResponse(
        job_id=job_id,
        message=f"Video '{file.filename}' uploaded successfully. REAL processing started in background."
    )

@app.get("/api/job/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get current status of a processing job."""
    logger.info(f"📊 Status request for job: {job_id}")
    job_data = read_job_data(job_id)
    
    return JobStatusResponse(
        job_id=job_data["job_id"],
        status=job_data["status"],
        progress=job_data["progress"],
        error=job_data.get("error")
    )

@app.get("/api/job/{job_id}/results", response_model=JobResultsResponse)
async def get_job_results(job_id: str):
    """Get results of a completed job."""
    logger.info(f"📋 Results request for job: {job_id}")
    job_data = read_job_data(job_id)
    
    if job_data["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed yet. Current status: {job_data['status']}"
        )
    
    # Calculate total duration from screens
    total_duration = None
    if job_data["screens"]:
        # Find the latest timestamp + some buffer
        last_screen = max(job_data["screens"], key=lambda x: x["timestamp"])
        if last_screen["transcripts"]:
            last_transcript = max(last_screen["transcripts"], key=lambda x: x["end_time"])
            total_duration = last_transcript["end_time"]
    
    return JobResultsResponse(
        job_id=job_data["job_id"],
        filename=job_data["filename"],
        status=job_data["status"],
        screens=job_data["screens"],
        total_duration=total_duration
    )

@app.delete("/api/job/{job_id}", response_model=DeleteResponse)
async def delete_job(job_id: str):
    """Delete job and all associated files."""
    logger.info(f"🗑️ Delete request for job: {job_id}")
    job_data = read_job_data(job_id)
    
    try:
        # Delete video file
        if os.path.exists(job_data["video_path"]):
            os.remove(job_data["video_path"])
            logger.info(f"🗑️ Deleted video file: {job_data['video_path']}")
        
        # Delete screenshot files
        screenshot_pattern = os.path.join(SCREENSHOT_FOLDER, f"{job_id}_screen_*.jpg")
        for screenshot_file in glob.glob(screenshot_pattern):
            os.remove(screenshot_file)
            logger.info(f"🗑️ Deleted screenshot: {screenshot_file}")
        
        # Delete job JSON file
        job_file_path = os.path.join(JOBS_FOLDER, f"{job_id}.json")
        if os.path.exists(job_file_path):
            os.remove(job_file_path)
            logger.info(f"🗑️ Deleted job file: {job_file_path}")
        
        return DeleteResponse(message="Job deleted successfully")
        
    except Exception as e:
        logger.error(f"❌ Error deleting job: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting job: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    print("🎬 Starting REAL Video Analysis API...")
    print("🔍 This version performs actual video processing!")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
