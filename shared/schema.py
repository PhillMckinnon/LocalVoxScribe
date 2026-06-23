from pydantic import BaseModel
from typing import Optional, List, Dict

class MediaTask(BaseModel):
    user_id: str
    chat_id: Optional[str] = None
    file_path: str
    action: str = "process"

class TranscriptionTask(BaseModel):
    user_id: str
    chat_id: Optional[str] = None
    audio_path: str
    language: str = "en"

class SummarizationTask(BaseModel):
    user_id: str
    chat_id: Optional[str] = None
    transcript: str
    custom_prompt: Optional[str] = ""
    speaker_data: Optional[List[Dict]] = None