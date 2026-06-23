from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime
from enum import Enum


#  Enums 

class MeetingStatus(str, Enum):
    PENDING = "pending"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


# Action Item 

class ActionItem(BaseModel):
    id: int
    task: str
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    priority: str = Field(default="medium")  # low | medium | high

    class Config:
        from_attributes = True


# Key Point 

class KeyPoint(BaseModel):
    id: int
    point: str
    category: Optional[str] = None


# Decision 

class Decision(BaseModel):
    id: int
    decision: str
    made_by: Optional[str] = None


# Participant 

class Participant(BaseModel):
    name: str
    role: Optional[str] = None
    speaking_time_percent: Optional[float] = None


# Meeting Schemas 

class MeetingBase(BaseModel):
    title: Optional[str] = "Untitled Meeting"


class MeetingCreate(MeetingBase):
    pass


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[MeetingStatus] = None


class TranscriptResponse(BaseModel):
    meeting_id: str
    transcript: str
    language: Optional[str] = None
    duration_seconds: Optional[float] = None
    word_count: Optional[int] = None


class SummaryResult(BaseModel):
    summary: str
    key_points: List[KeyPoint] = []
    action_items: List[ActionItem] = []
    participants: List[Participant] = []
    decisions: List[Decision] = []
    meeting_type: Optional[str] = None


class MeetingResponse(BaseModel):
    id: str
    title: str
    status: MeetingStatus

    # Audio
    audio_filename: Optional[str] = None
    audio_duration_seconds: Optional[float] = None
    audio_size_bytes: Optional[int] = None

    # Transcript
    transcript: Optional[str] = None
    transcript_language: Optional[str] = None
    word_count: Optional[int] = None

    # Summary
    summary: Optional[str] = None
    key_points: Optional[List[KeyPoint]] = None
    action_items: Optional[List[ActionItem]] = None
    participants: Optional[List[Participant]] = None
    decisions: Optional[List[Decision]] = None
    meeting_type: Optional[str] = None

    # Meta
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class MeetingListItem(BaseModel):
    id: str
    title: str
    status: MeetingStatus
    audio_duration_seconds: Optional[float] = None
    word_count: Optional[int] = None
    meeting_type: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Request Schemas 

class SummarizeRequest(BaseModel):
    meeting_id: str
    language: Optional[str] = "tr"


class TranscribeRequest(BaseModel):
    meeting_id: str


# Response Wrappers 

class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None


class ProcessingStatus(BaseModel):
    meeting_id: str
    status: MeetingStatus
    progress_message: str
    error: Optional[str] = None