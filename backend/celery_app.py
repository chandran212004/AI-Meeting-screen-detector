from celery import Celery
import os
from dotenv import load_dotenv
from video_processor import VideoProcessor
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Celery app with fallback to memory broker
try:
    # Try Redis first
    celery_app = Celery(
        "video_analysis",
        broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
        backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
        include=["celery_app"]
    )
except Exception:
    # Fallback to memory broker for development
    logger.warning("Redis not available, using memory broker (development only)")
    celery_app = Celery(
        "video_analysis",
        broker="memory://",
        backend="cache+memory://",
        include=["celery_app"]
    )

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Initialize video processor (will be loaded once per worker)
video_processor = None

def get_video_processor():
    """Get or create video processor instance."""
    global video_processor
    if video_processor is None:
        video_processor = VideoProcessor()
    return video_processor

@celery_app.task(bind=True)
def process_video_task(self, video_path: str, job_id: str, jobs_folder: str, screenshots_folder: str):
    """
    Celery task to process video in background.
    
    Args:
        video_path: Path to the uploaded video file
        job_id: Unique job identifier
        jobs_folder: Directory containing job JSON files
        screenshots_folder: Directory for saving screenshots
    """
    try:
        logger.info(f"Starting video processing for job {job_id}")
        
        # Get video processor instance
        processor = get_video_processor()
        
        # Process the video
        result = processor.process_video(
            video_path=video_path,
            job_id=job_id,
            jobs_folder=jobs_folder,
            screenshots_folder=screenshots_folder
        )
        
        logger.info(f"Completed video processing for job {job_id}")
        return result
        
    except Exception as e:
        logger.error(f"Error in video processing task for job {job_id}: {str(e)}")
        
        # Update job status to failed
        processor = get_video_processor()
        processor._update_job_status(job_id, jobs_folder, "failed", 0, error=str(e))
        
        # Re-raise the exception so Celery marks the task as failed
        raise e

@celery_app.task
def cleanup_old_jobs():
    """
    Periodic task to clean up old completed jobs.
    This can be scheduled to run daily to free up disk space.
    """
    # This is a placeholder for future implementation
    # Could delete jobs older than X days
    pass

if __name__ == "__main__":
    celery_app.start()
