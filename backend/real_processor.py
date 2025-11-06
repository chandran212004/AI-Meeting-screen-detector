"""
Real video processor that actually processes uploaded videos
"""
import cv2
import numpy as np
import json
import os
import uuid
from datetime import datetime
from typing import List, Dict, Any
from PIL import Image
import logging

# Import with error handling for optional dependencies
try:
    import whisper
    WHISPER_AVAILABLE = True
    print("✅ Whisper available for audio transcription")
except ImportError:
    WHISPER_AVAILABLE = False
    print("⚠️ Whisper not available - audio transcription will be skipped")

try:
    from skimage.metrics import structural_similarity as ssim
    SSIM_AVAILABLE = True
    print("✅ SSIM available for screen change detection")
except ImportError:
    SSIM_AVAILABLE = False
    print("⚠️ SSIM not available - using basic frame comparison")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RealVideoProcessor:
    def __init__(self):
        """Initialize real video processor."""
        self.ssim_threshold = 0.85
        self.frame_interval = 1.0  # Check every 1 second for faster processing
        
        # Initialize Whisper model if available
        if WHISPER_AVAILABLE:
            try:
                print("🔄 Loading Whisper model...")
                self.whisper_model = whisper.load_model("base")
                print("✅ Whisper model loaded successfully")
            except Exception as e:
                print(f"❌ Failed to load Whisper model: {e}")
                self.whisper_model = None
        else:
            self.whisper_model = None
        
    def process_video(self, video_path: str, job_id: str, jobs_folder: str, 
                     screenshots_folder: str) -> Dict[str, Any]:
        """
        Process real video - extract frames, detect changes, transcribe audio.
        """
        try:
            logger.info(f"🎬 Starting REAL video processing for: {video_path}")
            
            # Update job status
            self._update_job_status(job_id, jobs_folder, "processing", 10)
            
            # Get video information
            video_info = self._get_video_info(video_path)
            if not video_info:
                raise Exception("Could not read video file or unsupported codec")
            
            logger.info(f"📹 Video info: {video_info['duration']:.1f}s, {video_info['fps']:.1f} FPS, {video_info['width']}x{video_info['height']}")
            
            # Detect screen changes with REAL frame analysis
            self._update_job_status(job_id, jobs_folder, "processing", 30)
            screens = self._detect_real_screen_changes(video_path, job_id, screenshots_folder, video_info)
            
            # Transcribe audio with Whisper
            self._update_job_status(job_id, jobs_folder, "processing", 70)
            transcript_segments = self._transcribe_real_audio(video_path)
            
            # Synchronize transcripts with screens
            self._update_job_status(job_id, jobs_folder, "processing", 90)
            synchronized_screens = self._synchronize_transcripts(screens, transcript_segments)
            
            # Update job with final results
            self._update_job_status(job_id, jobs_folder, "completed", 100, screens=synchronized_screens)
            
            logger.info(f"✅ REAL processing completed: {len(synchronized_screens)} screens, {len(transcript_segments)} transcript segments")
            
            return {
                "status": "completed",
                "screens": synchronized_screens,
                "total_duration": video_info["duration"]
            }
            
        except Exception as e:
            logger.error(f"❌ Error processing video {job_id}: {str(e)}")
            self._update_job_status(job_id, jobs_folder, "failed", 0, error=str(e))
            raise e
    
    def _get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Extract real video information."""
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
    
    def _detect_real_screen_changes(self, video_path: str, job_id: str, 
                                  screenshots_folder: str, video_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        REAL screen change detection using actual video frames.
        """
        logger.info("🔍 Starting REAL screen change detection...")
        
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
        
        logger.info(f"📊 Processing {video_info['frame_count']} frames at {fps} FPS...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process frames at specified intervals
            if frame_number % frame_interval_frames == 0:
                timestamp = frame_number / fps
                
                # Convert frame to grayscale for comparison
                frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # Check if this is a screen change
                is_screen_change = False
                if prev_frame_gray is None:
                    # First frame is always a screen change
                    is_screen_change = True
                    logger.info(f"📸 Screen 1: First frame at {timestamp:.1f}s")
                else:
                    # Calculate similarity
                    if SSIM_AVAILABLE:
                        # Use SSIM for better accuracy
                        if frame_gray.shape != prev_frame_gray.shape:
                            frame_gray_resized = cv2.resize(frame_gray, 
                                                          (prev_frame_gray.shape[1], prev_frame_gray.shape[0]))
                        else:
                            frame_gray_resized = frame_gray
                        
                        ssim_score = ssim(prev_frame_gray, frame_gray_resized)
                        
                        if ssim_score < self.ssim_threshold:
                            is_screen_change = True
                            logger.info(f"📸 Screen {screen_number}: Change detected at {timestamp:.1f}s (SSIM: {ssim_score:.3f})")
                    else:
                        # Fallback to histogram comparison
                        hist1 = cv2.calcHist([prev_frame_gray], [0], None, [256], [0, 256])
                        hist2 = cv2.calcHist([frame_gray], [0], None, [256], [0, 256])
                        correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
                        
                        if correlation < 0.8:  # Threshold for histogram comparison
                            is_screen_change = True
                            logger.info(f"📸 Screen {screen_number}: Change detected at {timestamp:.1f}s (Hist: {correlation:.3f})")
                
                if is_screen_change:
                    # Save REAL screenshot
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
            logger.info("📸 No screen changes detected, using entire video as one screen")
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
        
        logger.info(f"✅ Detected {len(screens)} screen changes")
        return screens
    
    def _transcribe_real_audio(self, video_path: str) -> List[Dict[str, Any]]:
        """
        REAL audio transcription using Whisper.
        """
        if not self.whisper_model:
            logger.warning("⚠️ Whisper not available, skipping audio transcription")
            return []
        
        try:
            logger.info("🎤 Starting REAL audio transcription with Whisper...")
            result = self.whisper_model.transcribe(video_path)
            
            segments = []
            for i, segment in enumerate(result["segments"]):
                text = segment["text"].strip()
                if text:  # Only add non-empty segments
                    segments.append({
                        "text": text,
                        "start_time": segment["start"],
                        "end_time": segment["end"]
                    })
                    logger.info(f"🗣️ Segment {i+1}: '{text[:50]}...' ({segment['start']:.1f}s - {segment['end']:.1f}s)")
            
            logger.info(f"✅ Transcribed {len(segments)} audio segments")
            return segments
            
        except Exception as e:
            logger.error(f"❌ Audio transcription failed: {str(e)}")
            return []
    
    def _synchronize_transcripts(self, screens: List[Dict[str, Any]], 
                               transcript_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Synchronize REAL transcript segments with detected screens.
        """
        if not transcript_segments:
            logger.info("ℹ️ No transcript segments to synchronize")
            return screens
        
        logger.info(f"🔗 Synchronizing {len(transcript_segments)} transcript segments with {len(screens)} screens...")
        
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
            logger.info(f"📺 Screen {screen['screen_number']}: {len(screen_transcripts)} transcript segments ({screen_start:.1f}s - {screen_end:.1f}s)")
        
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

# Test the processor
if __name__ == "__main__":
    processor = RealVideoProcessor()
    print("🎬 Real Video Processor initialized successfully!")
    print(f"📊 SSIM available: {SSIM_AVAILABLE}")
    print(f"🎤 Whisper available: {WHISPER_AVAILABLE}")
