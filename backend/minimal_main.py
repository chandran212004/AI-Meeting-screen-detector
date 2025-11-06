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
import cv2
import numpy as np
from PIL import Image

from models import (
    JobStatus, JobStatusResponse, JobResultsResponse, 
    UploadResponse, DeleteResponse
)

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Video Analysis API (Minimal Mode)",
    description="API for video screen change detection - No audio transcription",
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
    
    print("🚀 Video Analysis API (Minimal Mode) started successfully")
    print("📝 Note: Audio transcription disabled due to PyTorch issues")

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
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error writing job data: {str(e)}")

def simple_frame_difference(frame1, frame2, threshold=30):
    """Simple frame difference calculation without SSIM."""
    # Convert to grayscale
    gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
    
    # Resize to same size if needed
    if gray1.shape != gray2.shape:
        gray2 = cv2.resize(gray2, (gray1.shape[1], gray1.shape[0]))
    
    # Calculate absolute difference
    diff = cv2.absdiff(gray1, gray2)
    
    # Calculate mean difference
    mean_diff = np.mean(diff)
    
    # Return True if difference is significant
    return mean_diff > threshold

def process_video_simple(video_path: str, job_id: str) -> List[dict]:
    """Simple video processing without Whisper."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise Exception("Could not open video file")
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(fps * 0.5)  # Check every 0.5 seconds
    
    screens = []
    prev_frame = None
    screen_number = 1
    frame_number = 0
    
    print(f"📹 Processing video: {fps} FPS, checking every {frame_interval} frames")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Process frames at specified intervals
        if frame_number % frame_interval == 0:
            timestamp = frame_number / fps
            
            # Check if this is a screen change
            is_screen_change = False
            if prev_frame is None:
                # First frame is always a screen change
                is_screen_change = True
            else:
                # Use simple frame difference
                is_screen_change = simple_frame_difference(prev_frame, frame)
            
            if is_screen_change:
                # Save screenshot
                screenshot_filename = f"{job_id}_screen_{screen_number}.jpg"
                screenshot_path = os.path.join(SCREENSHOT_FOLDER, screenshot_filename)
                
                # Resize and save image
                pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                pil_image = pil_image.resize((1280, 720), Image.Resampling.LANCZOS)
                pil_image.save(screenshot_path, "JPEG", quality=85, optimize=True)
                
                # Add screen to list
                screens.append({
                    "screen_number": screen_number,
                    "timestamp": timestamp,
                    "screenshot_path": f"/uploads/screenshots/{screenshot_filename}",
                    "transcripts": [{
                        "start_time": timestamp,
                        "end_time": timestamp + 5.0,  # Default 5 second duration
                        "text": f"Screen {screen_number} - Audio transcription unavailable (PyTorch issue)"
                    }]
                })
                
                print(f"📸 Screen {screen_number} detected at {timestamp:.1f}s")
                screen_number += 1
                prev_frame = frame.copy()
        
        frame_number += 1
    
    cap.release()
    
    # If no screens detected, create one screen for the entire video
    if not screens:
        # Capture first frame as screenshot
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        if ret:
            screenshot_filename = f"{job_id}_screen_1.jpg"
            screenshot_path = os.path.join(SCREENSHOT_FOLDER, screenshot_filename)
            
            pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            pil_image = pil_image.resize((1280, 720), Image.Resampling.LANCZOS)
            pil_image.save(screenshot_path, "JPEG", quality=85, optimize=True)
            
            screens.append({
                "screen_number": 1,
                "timestamp": 0.0,
                "screenshot_path": f"/uploads/screenshots/{screenshot_filename}",
                "transcripts": [{
                    "start_time": 0.0,
                    "end_time": 60.0,
                    "text": "Single screen detected - Audio transcription unavailable (PyTorch issue)"
                }]
            })
        cap.release()
    
    return screens

@app.post("/api/upload-video", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)):
    """Upload video file and process it (screen detection only)."""
    print(f"📤 Upload started: {file.filename}")
    
    # Validate file
    validate_video_file(file)
    
    # Check file size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    print(f"🆔 Job ID: {job_id}")
    
    # Save video file
    file_extension = os.path.splitext(file.filename)[1]
    video_filename = f"{job_id}{file_extension}"
    video_path = os.path.join(UPLOAD_FOLDER, video_filename)
    
    try:
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        print(f"💾 Video saved: {video_path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")
    
    # Create initial job data
    job_data = {
        "job_id": job_id,
        "filename": file.filename,
        "video_path": video_path,
        "status": "processing",
        "progress": 50,
        "error": None,
        "created_at": datetime.now().isoformat(),
        "completed_at": None,
        "screens": []
    }
    
    write_job_data(job_id, job_data)
    
    try:
        # Process video (screen detection only)
        print("🔍 Starting screen detection...")
        screens = process_video_simple(video_path, job_id)
        
        # Update job with results
        job_data.update({
            "status": "completed",
            "progress": 100,
            "completed_at": datetime.now().isoformat(),
            "screens": screens
        })
        
        write_job_data(job_id, job_data)
        print(f"✅ Processing completed: {len(screens)} screens detected")
        
        return UploadResponse(
            job_id=job_id,
            message=f"Video processed successfully. {len(screens)} screens detected."
        )
        
    except Exception as e:
        print(f"❌ Processing error: {str(e)}")
        job_data.update({
            "status": "failed",
            "error": str(e)
        })
        write_job_data(job_id, job_data)
        
        raise HTTPException(status_code=500, detail=f"Error processing video: {str(e)}")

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
    
    return JobResultsResponse(
        job_id=job_data["job_id"],
        filename=job_data["filename"],
        status=job_data["status"],
        screens=job_data["screens"],
        total_duration=300.0  # Default duration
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
        "message": "Video Analysis API (Minimal Mode)",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
        "note": "Audio transcription disabled due to PyTorch compatibility issues"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
