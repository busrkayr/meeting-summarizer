from sqlalchemy import Column, String, Text, DateTime, Integer, Float, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum
import uuid

Base = declarative_base()


class MeetingStatus(str, enum.Enum):
    PENDING = "pending"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False, default="Untitled Meeting")
    status = Column(Enum(MeetingStatus), default=MeetingStatus.PENDING, nullable=False)

    # Audio
    audio_filename = Column(String(255), nullable=True)
    audio_path = Column(String(500), nullable=True)
    audio_duration_seconds = Column(Float, nullable=True)
    audio_size_bytes = Column(Integer, nullable=True)

    # Transcription
    transcript = Column(Text, nullable=True)
    transcript_language = Column(String(10), nullable=True)
    word_count = Column(Integer, nullable=True)

    # Summary
    summary = Column(Text, nullable=True)
    key_points = Column(Text, nullable=True)      
    action_items = Column(Text, nullable=True)    
    participants = Column(Text, nullable=True)    
    decisions = Column(Text, nullable=True)       
    meeting_type = Column(String(100), nullable=True)

    # Meta
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<Meeting id={self.id} title='{self.title}' status={self.status}>"