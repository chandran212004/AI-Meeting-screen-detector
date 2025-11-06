from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class TranscriptSegment(BaseModel):
    text: str
    start_time: float
    end_time: float

class Screen(BaseModel):
    screen_number: int
    timestamp: float
    screenshot_path: str
    transcripts: List[TranscriptSegment] = []

class JobStatus(BaseModel):
    job_id: str
    filename: str
    video_path: str
    status: str  # queued, processing, completed, failed
    progress: int = 0
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    screens: List[Screen] = []

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    error: Optional[str] = None

class JobResultsResponse(BaseModel):
    job_id: str
    filename: str
    status: str
    screens: List[Screen]
    total_duration: Optional[float] = None

class UploadResponse(BaseModel):
    job_id: str
    message: str

class DeleteResponse(BaseModel):
    message: str
