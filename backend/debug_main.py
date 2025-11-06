"""
Debug version of main.py that works without Redis/Celery for testing
"""
from fastapi import FastAPI, File, UploadFile, HTTPException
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
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from models import (
    JobStatus, JobStatusResponse, JobResultsResponse, 
    UploadResponse, DeleteResponse
)

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Video Analysis API (Debug Mode)",
    description="Debug version of API for testing without Redis/Celery",
    version="1.0.0-debug"
)

# CORS configuration - more permissive for debugging
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for debugging
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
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
    logger.info(f"Created directories: {UPLOAD_FOLDER}, {SCREENSHOT_FOLDER}, {JOBS_FOLDER}")

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    create_directories()
    logger.info("Video Analysis API (Debug Mode) started successfully")

# Mount static files after app creation but before startup
try:
    if os.path.exists("uploads"):
        app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
        logger.info("Mounted static files for /uploads")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")

def validate_video_file(file: UploadFile) -> None:
    """Validate uploaded video file."""
    # Check file extension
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

@app.post("/api/upload-video", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """
    Upload video file and create job (debug mode - no processing).
    """
    logger.info(f"Received upload request for file: {file.filename}")
    
    # Validate file
    validate_video_file(file)
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    logger.info(f"File size: {file_size} bytes")
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    logger.info(f"Generated job ID: {job_id}")
    
    # Save video file
    file_extension = os.path.splitext(file.filename)[1]
    video_filename = f"{job_id}{file_extension}"
    video_path = os.path.join(UPLOAD_FOLDER, video_filename)
    
    try:
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"Saved video to: {video_path}")
    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    # Create job data (debug mode - simulate processing)
    job_data = {
        "job_id": job_id,
        "filename": file.filename,
        "video_path": video_path,
        "status": "completed",  # Skip processing in debug mode
        "progress": 100,
        "error": None,
        "created_at": datetime.now().isoformat(),
        "completed_at": datetime.now().isoformat(),
        "screens": [
            {
                "screen_number": 1,
                "timestamp": 0.0,
                "screenshot_path": "uploads/screenshots/debug_placeholder.jpg",
                "transcripts": [
                    {
                        "text": "Debug mode: This is a simulated transcript for testing purposes.",
                        "start_time": 0.0,
                        "end_time": 5.0
                    }
                ]
            }
        ]
    }
    
    # Save job data
    write_job_data(job_id, job_data)
    
    # Create a placeholder screenshot for debug mode
    try:
        placeholder_path = os.path.join(SCREENSHOT_FOLDER, "debug_placeholder.jpg")
        if not os.path.exists(placeholder_path):
            # Create a simple placeholder image
            from PIL import Image, ImageDraw, ImageFont
            img = Image.new('RGB', (1280, 720), color='lightgray')
            draw = ImageDraw.Draw(img)
            
            # Try to use a default font, fallback to basic if not available
            try:
                font = ImageFont.truetype("arial.ttf", 48)
            except:
                font = ImageFont.load_default()
            
            text = "DEBUG MODE\nPlaceholder Screenshot"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (1280 - text_width) // 2
            y = (720 - text_height) // 2
            
            draw.text((x, y), text, fill='black', font=font, align='center')
            img.save(placeholder_path, "JPEG", quality=85)
            logger.info(f"Created placeholder screenshot: {placeholder_path}")
    except Exception as e:
        logger.warning(f"Could not create placeholder screenshot: {e}")
    
    return UploadResponse(
        job_id=job_id,
        message="Video uploaded successfully. Debug mode: Processing simulated."
    )

@app.get("/api/job/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get current status of a processing job."""
    logger.info(f"Status request for job: {job_id}")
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
    logger.info(f"Results request for job: {job_id}")
    job_data = read_job_data(job_id)
    
    if job_data["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job not completed yet. Current status: {job_data['status']}"
        )
    
    # Calculate total duration from screens
    total_duration = 60.0  # Default for debug mode
    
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
    logger.info(f"Delete request for job: {job_id}")
    job_data = read_job_data(job_id)
    
    try:
        # Delete video file
        if os.path.exists(job_data["video_path"]):
            os.remove(job_data["video_path"])
            logger.info(f"Deleted video file: {job_data['video_path']}")
        
        # Delete screenshot files
        screenshot_pattern = os.path.join(SCREENSHOT_FOLDER, f"{job_id}_screen_*.jpg")
        for screenshot_file in glob.glob(screenshot_pattern):
            os.remove(screenshot_file)
            logger.info(f"Deleted screenshot: {screenshot_file}")
        
        # Delete job JSON file
        job_file_path = os.path.join(JOBS_FOLDER, f"{job_id}.json")
        if os.path.exists(job_file_path):
            os.remove(job_file_path)
            logger.info(f"Deleted job file: {job_file_path}")
        
        return DeleteResponse(message="Job deleted successfully")
        
    except Exception as e:
        logger.error(f"Error deleting job: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting job: {str(e)}")

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy", 
        "mode": "debug",
        "timestamp": datetime.now().isoformat(),
        "redis_required": False,
        "celery_required": False
    }

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Video Analysis API (Debug Mode)",
        "version": "1.0.0-debug",
        "docs": "/docs",
        "health": "/api/health",
        "note": "This is debug mode - no actual video processing occurs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
