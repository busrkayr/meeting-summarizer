import json
import logging
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, desc

from config import settings
from models.meeting import Base, Meeting, MeetingStatus
from models.schemas import SummaryResult

logger = logging.getLogger(__name__)

#  Engine & Session 

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    """Tabloları oluştur."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Veritabanı tabloları hazır")


async def get_db():
    """FastAPI dependency injection için session üreteci."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# Storage Service 

class StorageService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # Create

    async def create_meeting(self, title: str = "Untitled Meeting") -> Meeting:
        meeting = Meeting(title=title)
        self.db.add(meeting)
        await self.db.commit()
        await self.db.refresh(meeting)
        logger.info(f"Toplantı oluşturuldu: {meeting.id}")
        return meeting

    #  Read 

    async def get_meeting(self, meeting_id: str) -> Optional[Meeting]:
        result = await self.db.execute(
            select(Meeting).where(Meeting.id == meeting_id)
        )
        return result.scalar_one_or_none()

    async def get_all_meetings(
        self, limit: int = 50, offset: int = 0
    ) -> List[Meeting]:
        result = await self.db.execute(
            select(Meeting)
            .order_by(desc(Meeting.created_at))
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    # Update: Audio 

    async def update_audio_info(
        self,
        meeting_id: str,
        filename: str,
        path: str,
        size_bytes: int,
    ) -> Optional[Meeting]:
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return None

        meeting.audio_filename = filename
        meeting.audio_path = path
        meeting.audio_size_bytes = size_bytes
        meeting.status = MeetingStatus.TRANSCRIBING

        await self.db.commit()
        await self.db.refresh(meeting)
        return meeting

    #  Update: Transcript

    async def update_transcript(
        self,
        meeting_id: str,
        transcript: str,
        language: Optional[str] = None,
        duration: Optional[float] = None,
        word_count: Optional[int] = None,
    ) -> Optional[Meeting]:
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return None

        meeting.transcript = transcript
        meeting.transcript_language = language
        meeting.audio_duration_seconds = duration
        meeting.word_count = word_count
        meeting.status = MeetingStatus.SUMMARIZING

        await self.db.commit()
        await self.db.refresh(meeting)
        logger.info(f"Transkript kaydedildi: {meeting_id} ({word_count} kelime)")
        return meeting

    #  Update: Summary 

    async def update_summary(
        self,
        meeting_id: str,
        result: SummaryResult,
    ) -> Optional[Meeting]:
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return None

        meeting.summary = result.summary
        meeting.meeting_type = result.meeting_type
        meeting.status = MeetingStatus.COMPLETED
        meeting.completed_at = datetime.now(timezone.utc)

        meeting.key_points = json.dumps(
            [kp.model_dump() for kp in result.key_points],
            ensure_ascii=False,
        )
        meeting.action_items = json.dumps(
            [ai.model_dump() for ai in result.action_items],
            ensure_ascii=False,
        )
        meeting.participants = json.dumps(
            [p.model_dump() for p in result.participants],
            ensure_ascii=False,
        )
        meeting.decisions = json.dumps(
            [d.model_dump() for d in result.decisions],
            ensure_ascii=False,
        )

        await self.db.commit()
        await self.db.refresh(meeting)
        logger.info(f"Özet kaydedildi: {meeting_id}")
        return meeting

    # Update: Status 

    async def update_status(
        self,
        meeting_id: str,
        status: MeetingStatus,
        error_message: Optional[str] = None,
    ) -> Optional[Meeting]:
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return None

        meeting.status = status
        if error_message:
            meeting.error_message = error_message

        await self.db.commit()
        await self.db.refresh(meeting)
        return meeting

    # Delete 

    async def delete_meeting(self, meeting_id: str) -> bool:
        meeting = await self.get_meeting(meeting_id)
        if not meeting:
            return False

        await self.db.delete(meeting)
        await self.db.commit()
        logger.info(f"Toplantı silindi: {meeting_id}")
        return True

    #  Helpers 

    @staticmethod
    def deserialize_meeting(meeting: Meeting) -> dict:
        """JSON alanlarını parse ederek dict döndürür."""
        data = {
            "id": meeting.id,
            "title": meeting.title,
            "status": meeting.status,
            "audio_filename": meeting.audio_filename,
            "audio_duration_seconds": meeting.audio_duration_seconds,
            "audio_size_bytes": meeting.audio_size_bytes,
            "transcript": meeting.transcript,
            "transcript_language": meeting.transcript_language,
            "word_count": meeting.word_count,
            "summary": meeting.summary,
            "meeting_type": meeting.meeting_type,
            "error_message": meeting.error_message,
            "created_at": meeting.created_at,
            "updated_at": meeting.updated_at,
            "completed_at": meeting.completed_at,
        }

        for field in ["key_points", "action_items", "participants", "decisions"]:
            raw = getattr(meeting, field)
            try:
                data[field] = json.loads(raw) if raw else []
            except (json.JSONDecodeError, TypeError):
                data[field] = []

        return data