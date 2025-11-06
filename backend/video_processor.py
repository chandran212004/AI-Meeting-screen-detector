import cv2
import numpy as np
import json
import os
import uuid
from datetime import datetime
from typing import List, Tuple, Dict, Any
from PIL import Image
import logging

# Import with error handling for optional dependencies
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logging.warning("Whisper not available - audio transcription will be skipped")

try:
    from skimage.metrics import structural_similarity as ssim
    SSIM_AVAILABLE = True
except ImportError:
    SSIM_AVAILABLE = False
    logging.warning("scikit-image not available - using basic frame comparison")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoProcessor:
    def __init__(self, whisper_model_name: str = "base"):
        """Initialize video processor with Whisper model."""
        self.whisper_model_name = whisper_model_name
        self.whisper_model = None  # Lazy load
        self.ssim_threshold = 0.85
        self.frame_interval = 0.5  # seconds
        
    def _get_whisper_model(self):
        """Lazy load Whisper model."""
        if self.whisper_model is None:
            print(f"🔄 Loading Whisper model: {self.whisper_model_name}")
            self.whisper_model = whisper.load_model(self.whisper_model_name)
            print(f"✅ Whisper model loaded successfully")
        return self.whisper_model
        
    def process_video(self, video_path: str, job_id: str, jobs_folder: str, 
                     screenshots_folder: str) -> Dict[str, Any]:
        """
        Main video processing function that detects screen changes and transcribes audio.
        
        Args:
            video_path: Path to the video file
            job_id: Unique job identifier
            jobs_folder: Directory for job JSON files
            screenshots_folder: Directory for screenshot images
            
        Returns:
            Dictionary containing processing results
        """
        try:
            # Update job status to processing
            self._update_job_status(job_id, jobs_folder, "processing", 10)
            
            # Extract video information
            video_info = self._get_video_info(video_path)
            if not video_info:
                raise Exception("Could not read video file or unsupported codec")
            
            # Detect screen changes
            self._update_job_status(job_id, jobs_folder, "processing", 30)
            screens = self._detect_screen_changes(video_path, job_id, screenshots_folder, video_info)
            
            # Transcribe audio
            self._update_job_status(job_id, jobs_folder, "processing", 60)
            transcript_segments = self._transcribe_audio(video_path)
            
            # Synchronize transcripts with screens
            self._update_job_status(job_id, jobs_folder, "processing", 80)
            synchronized_screens = self._synchronize_transcripts(screens, transcript_segments)
            
            # Update job with final results
            self._update_job_status(job_id, jobs_folder, "completed", 100, 
                                  screens=synchronized_screens)
            
            return {
                "status": "completed",
                "screens": synchronized_screens,
                "total_duration": video_info["duration"]
            }
            
        except Exception as e:
            logger.error(f"Error processing video {job_id}: {str(e)}")
            self._update_job_status(job_id, jobs_folder, "failed", 0, error=str(e))
            raise e
    
    def _get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Extract basic video information."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        return {
            "fps": fps,
            "frame_count": frame_count,
            "width": width,
            "height": height,
            "duration": duration
        }
    
    def _detect_screen_changes(self, video_path: str, job_id: str, 
                             screenshots_folder: str, video_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect screen changes using SSIM comparison.
        
        Returns:
            List of screen dictionaries with timestamps and screenshot paths
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise Exception("Could not open video file")
        
        fps = video_info["fps"]
        frame_interval_frames = int(fps * self.frame_interval)
        
        screens = []
        prev_frame_gray = None
        screen_number = 1
        frame_number = 0
        
        # Ensure screenshots directory exists
        os.makedirs(screenshots_folder, exist_ok=True)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process frames at specified intervals
            if frame_number % frame_interval_frames == 0:
                timestamp = frame_number / fps
                
                # Convert frame to grayscale for SSIM comparison
                frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # Check if this is a screen change
                is_screen_change = False
                if prev_frame_gray is None:
                    # First frame is always a screen change
                    is_screen_change = True
                else:
                    # Resize frames to same size for comparison
                    if frame_gray.shape != prev_frame_gray.shape:
                        frame_gray_resized = cv2.resize(frame_gray, 
                                                      (prev_frame_gray.shape[1], prev_frame_gray.shape[0]))
                    else:
                        frame_gray_resized = frame_gray
                    
                    # Calculate SSIM
                    ssim_score = ssim(prev_frame_gray, frame_gray_resized)
                    
                    if ssim_score < self.ssim_threshold:
                        is_screen_change = True
                
                if is_screen_change:
                    # Save screenshot
                    screenshot_filename = f"{job_id}_screen_{screen_number}.jpg"
                    screenshot_path = os.path.join(screenshots_folder, screenshot_filename)
                    
                    # Resize and compress image
                    pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                    pil_image = pil_image.resize((1280, 720), Image.Resampling.LANCZOS)
                    pil_image.save(screenshot_path, "JPEG", quality=85, optimize=True)
                    
                    # Add screen to list
                    screens.append({
                        "screen_number": screen_number,
                        "timestamp": timestamp,
                        "screenshot_path": screenshot_path,
                        "transcripts": []
                    })
                    
                    screen_number += 1
                    prev_frame_gray = frame_gray.copy()
            
            frame_number += 1
        
        cap.release()
        
        # If no screens detected, create one screen for the entire video
        if not screens:
            # Capture first frame as screenshot
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            if ret:
                screenshot_filename = f"{job_id}_screen_1.jpg"
                screenshot_path = os.path.join(screenshots_folder, screenshot_filename)
                
                pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                pil_image = pil_image.resize((1280, 720), Image.Resampling.LANCZOS)
                pil_image.save(screenshot_path, "JPEG", quality=85, optimize=True)
                
                screens.append({
                    "screen_number": 1,
                    "timestamp": 0.0,
                    "screenshot_path": screenshot_path,
                    "transcripts": []
                })
            cap.release()
        
        logger.info(f"Detected {len(screens)} screen changes for job {job_id}")
        return screens
    
    def _transcribe_audio(self, video_path: str) -> List[Dict[str, Any]]:
        """
        Transcribe audio using Whisper.
        
        Returns:
            List of transcript segments with text and timestamps
        """
        try:
            whisper_model = self._get_whisper_model()
            
            # Try transcription with error handling for FFmpeg issues
            result = whisper_model.transcribe(
                video_path,
                fp16=False,  # Use FP32 for CPU compatibility
                verbose=False  # Reduce verbose output
            )
            
            segments = []
            for segment in result["segments"]:
                segments.append({
                    "text": segment["text"].strip(),
                    "start_time": segment["start"],
                    "end_time": segment["end"]
                })
            
            logger.info(f"Transcribed {len(segments)} audio segments")
            return segments
            
        except Exception as e:
            logger.warning(f"Audio transcription failed: {str(e)}")
            # Return empty segments - system will work without transcription
            return []
    
    def _synchronize_transcripts(self, screens: List[Dict[str, Any]], 
                               transcript_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Synchronize transcript segments with detected screens.
        
        Args:
            screens: List of detected screens with timestamps
            transcript_segments: List of transcript segments with timestamps
            
        Returns:
            List of screens with synchronized transcripts
        """
        if not transcript_segments:
            # If no transcription available, add placeholder transcripts
            for i, screen in enumerate(screens):
                screen_start = screen["timestamp"]
                screen_end = screens[i + 1]["timestamp"] if i + 1 < len(screens) else screen_start + 30
                
                screen["transcripts"] = [{
                    "text": f"Screen {screen['screen_number']} - Audio transcription unavailable",
                    "start_time": screen_start,
                    "end_time": screen_end
                }]
            return screens
        
        # Calculate end timestamps for each screen
        for i, screen in enumerate(screens):
            screen_start = screen["timestamp"]
            
            # End timestamp is the start of next screen, or end of video
            if i + 1 < len(screens):
                screen_end = screens[i + 1]["timestamp"]
            else:
                # For last screen, use the end of last transcript segment or add buffer
                if transcript_segments:
                    screen_end = max(seg["end_time"] for seg in transcript_segments) + 1
                else:
                    screen_end = screen_start + 60  # Default 1 minute buffer
            
            # Find transcript segments that fall within this screen's timeframe
            screen_transcripts = []
            for segment in transcript_segments:
                # Segment belongs to this screen if it starts within the screen's timeframe
                if screen_start <= segment["start_time"] < screen_end:
                    screen_transcripts.append({
                        "text": segment["text"],
                        "start_time": segment["start_time"],
                        "end_time": segment["end_time"]
                    })
            
            screen["transcripts"] = screen_transcripts
        
        return screens
    
    def _update_job_status(self, job_id: str, jobs_folder: str, status: str, 
                          progress: int, error: str = None, screens: List[Dict[str, Any]] = None):
        """Update job status in JSON file."""
        job_file_path = os.path.join(jobs_folder, f"{job_id}.json")
        
        try:
            # Read existing job data
            if os.path.exists(job_file_path):
                with open(job_file_path, 'r') as f:
                    job_data = json.load(f)
            else:
                # This shouldn't happen, but handle gracefully
                job_data = {"job_id": job_id}
            
            # Update status
            job_data["status"] = status
            job_data["progress"] = progress
            
            if error:
                job_data["error"] = error
            
            if status == "completed":
                job_data["completed_at"] = datetime.now().isoformat()
            
            if screens:
                job_data["screens"] = screens
            
            # Write updated data
            with open(job_file_path, 'w') as f:
                json.dump(job_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to update job status for {job_id}: {str(e)}")
