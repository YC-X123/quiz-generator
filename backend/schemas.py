from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from datetime import datetime


class QuestionCreate(BaseModel):
    content: str
    type: str = "单选题"
    subject: str = ""
    difficulty: str = "中"
    options: Optional[List[str]] = None
    answer: str = ""
    explanation: str = ""
    tags: List[str] = []
    prompt_options: Dict = {}
    education_level: str = ""


class QuestionUpdate(BaseModel):
    content: Optional[str] = None
    type: Optional[str] = None
    subject: Optional[str] = None
    difficulty: Optional[str] = None
    options: Optional[List[str]] = None
    answer: Optional[str] = None
    explanation: Optional[str] = None
    tags: Optional[List[str]] = None
    education_level: Optional[str] = None


class QuestionResponse(BaseModel):
    id: int
    content: str
    type: str
    subject: str
    difficulty: str
    options: Optional[Any] = None
    answer: str
    explanation: str
    tags: List[str]
    prompt_options: dict
    created_at: datetime
    updated_at: datetime
    image_count: int
    audio_path: str
    video_path: str = ""
    compose_status: str = "none"
    education_level: str = ""

    class Config:
        from_attributes = True


class QuestionGenerateRequest(BaseModel):
    subject: str = ""
    difficulty: str = "中"
    question_type: str = "单选题"
    count: int = 5
    tags: List[str] = []
    education_level: str = ""
    additional_instructions: str = ""
    answer: str = ""


class ComposeRequest(BaseModel):
    question_ids: List[int]
    image_path: str
    style: str = "default"
    with_audio: bool = True


class PaginatedResponse(BaseModel):
    items: List[QuestionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class BatchComposeRequest(BaseModel):
    question_ids: List[int]
    image_path: str = ""
    style: str = "default"
    with_audio: bool = True
