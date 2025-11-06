from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import os
import json
import uuid
import shutil
import glob
from datetime import datetime
from typing import List
from dotenv import load_dotenv

from models import (
    JobStatus, JobStatusResponse, JobResultsResponse, 
    UploadResponse, DeleteResponse
)
from celery_app import process_video_task

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Video Analysis API",
    description="API for video screen change detection and speech transcription",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# Configuration
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads/videos")
SCREENSHOT_FOLDER = os.getenv("SCREENSHOT_FOLDER", "uploads/screenshots")
JOBS_FOLDER = os.getenv("JOBS_FOLDER", "jobs")
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "524288000"))  # 500MB

# Allowed video extensions
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv"}

def create_directories():
    """Create necessary directories if they don't exist."""
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(SCREENSHOT_FOLDER, exist_ok=True)
    os.makedirs(JOBS_FOLDER, exist_ok=True)

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    create_directories()
    
    # Mount static files for serving screenshots
    app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
    
    print("Video Analysis API started successfully")

def validate_video_file(file: UploadFile) -> None:
    """Validate uploaded video file."""
    # Check file extension
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Note: File size validation is handled by FastAPI's File() with size limits
    # We'll check it during upload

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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error writing job data: {str(e)}")

@app.post("/api/upload-video", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """
    Upload video file and queue processing task.
    
    Returns job_id immediately for status tracking.
    """
    # Validate file
    validate_video_file(file)
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Save video file
    file_extension = os.path.splitext(file.filename)[1]
    video_filename = f"{job_id}{file_extension}"
    video_path = os.path.join(UPLOAD_FOLDER, video_filename)
    
    try:
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    # Create job data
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
    
    # Save job data
    write_job_data(job_id, job_data)
    
    # Process video synchronously (skip Celery for now)
    print(f"🔄 Processing video synchronously for job {job_id}")
    
    # Import video processor for synchronous processing
    from video_processor import VideoProcessor
    
    try:
        # Process video synchronously
        processor = VideoProcessor()
        result = processor.process_video(
            video_path=video_path,
            job_id=job_id,
            jobs_folder=JOBS_FOLDER,
            screenshots_folder=SCREENSHOT_FOLDER
        )
        print(f"✅ Synchronous processing completed for job {job_id}")
    except Exception as sync_error:
        print(f"❌ Synchronous processing failed: {str(sync_error)}")
        # Clean up if synchronous processing fails
        if os.path.exists(video_path):
            os.remove(video_path)
        job_file = os.path.join(JOBS_FOLDER, f"{job_id}.json")
        if os.path.exists(job_file):
            os.remove(job_file)
        raise HTTPException(status_code=500, detail=f"Error processing video: {str(sync_error)}")
    
    return UploadResponse(
        job_id=job_id,
        message="Video uploaded successfully. Processing started."
    )

@app.get("/api/job/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get current status of a processing job."""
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
    job_data = read_job_data(job_id)
    
    try:
        # Delete video file
        if os.path.exists(job_data["video_path"]):
            os.remove(job_data["video_path"])
        
        # Delete screenshot files
        screenshot_pattern = os.path.join(SCREENSHOT_FOLDER, f"{job_id}_screen_*.jpg")
        for screenshot_file in glob.glob(screenshot_pattern):
            os.remove(screenshot_file)
        
        # Delete job JSON file
        job_file_path = os.path.join(JOBS_FOLDER, f"{job_id}.json")
        if os.path.exists(job_file_path):
            os.remove(job_file_path)
        
        return DeleteResponse(message="Job deleted successfully")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting job: {str(e)}")

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Video Analysis API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
