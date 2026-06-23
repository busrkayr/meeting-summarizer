import os
import logging
from pathlib import Path
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models.meeting import MeetingStatus
from models.schemas import MeetingResponse, MeetingListItem, SummaryResult
from services.whisper_service import get_whisper_singleton
from services.llm_service import get_llm_service
from services.storage_service import StorageService
from utils.audio import validate_audio_file, get_audio_duration
from utils.helpers import build_meeting_response

logger = logging.getLogger(__name__)


class MeetingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.storage = StorageService(db)
        self.whisper = get_whisper_singleton()
        self.llm = get_llm_service()

    # Upload & Transcribe 

    async def upload_and_transcribe(
        self,
        file_content: bytes,
        filename: str,
        title: Optional[str] = None,
        language: str = "tr",
    ) -> MeetingResponse:
        """
        Ses dosyasını yükler, transkripsiyon + özet işlemini tek seferde çalıştırır.
        """
        # 1. Toplantı kaydı oluştur
        meeting_title = title or Path(filename).stem
        meeting = await self.storage.create_meeting(title=meeting_title)
        meeting_id = meeting.id

        try:
            # 2. Dosyayı kaydet
            audio_path = await self._save_audio(
                meeting_id, filename, file_content
            )

            await self.storage.update_audio_info(
                meeting_id=meeting_id,
                filename=filename,
                path=str(audio_path),
                size_bytes=len(file_content),
            )

            # 3. Transkripsiyon
            logger.info(f"[{meeting_id}] Transkripsiyon başlıyor...")
            transcript_result = await self.whisper.transcribe(str(audio_path))

            await self.storage.update_transcript(
                meeting_id=meeting_id,
                transcript=transcript_result.text,
                language=transcript_result.language,
                duration=transcript_result.duration,
                word_count=transcript_result.word_count,
            )

            # 4. Özet & Aksiyon çıkarma
            logger.info(f"[{meeting_id}] Özet çıkarılıyor...")
            summary_result = await self.llm.summarize(
                transcript_result.text, language=language
            )

            meeting = await self.storage.update_summary(meeting_id, summary_result)

            logger.info(f"[{meeting_id}] İşlem tamamlandı ✅")
            return build_meeting_response(
                self.storage.deserialize_meeting(meeting)
            )

        except Exception as e:
            logger.error(f"[{meeting_id}] Hata: {e}")
            await self.storage.update_status(
                meeting_id,
                MeetingStatus.FAILED,
                error_message=str(e),
            )
            raise

    #  Transcribe Only 

    async def transcribe_only(self, meeting_id: str) -> MeetingResponse:
        """Sadece transkripsiyon yapar, özet çıkarmaz."""
        meeting = await self.storage.get_meeting(meeting_id)
        if not meeting:
            raise ValueError(f"Toplantı bulunamadı: {meeting_id}")

        if not meeting.audio_path:
            raise ValueError("Ses dosyası bulunamadı")

        try:
            await self.storage.update_status(meeting_id, MeetingStatus.TRANSCRIBING)
            result = await self.whisper.transcribe(meeting.audio_path)

            meeting = await self.storage.update_transcript(
                meeting_id=meeting_id,
                transcript=result.text,
                language=result.language,
                duration=result.duration,
                word_count=result.word_count,
            )

            return build_meeting_response(
                self.storage.deserialize_meeting(meeting)
            )

        except Exception as e:
            await self.storage.update_status(
                meeting_id, MeetingStatus.FAILED, str(e)
            )
            raise

    #  Summarize Only 

    async def summarize_only(
        self, meeting_id: str, language: str = "tr"
    ) -> MeetingResponse:
        """Mevcut transkripti özetler."""
        meeting = await self.storage.get_meeting(meeting_id)
        if not meeting:
            raise ValueError(f"Toplantı bulunamadı: {meeting_id}")

        if not meeting.transcript:
            raise ValueError("Önce transkripsiyon yapılmalı")

        try:
            await self.storage.update_status(meeting_id, MeetingStatus.SUMMARIZING)
            result = await self.llm.summarize(meeting.transcript, language)
            meeting = await self.storage.update_summary(meeting_id, result)

            return build_meeting_response(
                self.storage.deserialize_meeting(meeting)
            )

        except Exception as e:
            await self.storage.update_status(
                meeting_id, MeetingStatus.FAILED, str(e)
            )
            raise

    #  Get / List / Delete 

    async def get_meeting(self, meeting_id: str) -> MeetingResponse:
        meeting = await self.storage.get_meeting(meeting_id)
        if not meeting:
            raise ValueError(f"Toplantı bulunamadı: {meeting_id}")
        return build_meeting_response(self.storage.deserialize_meeting(meeting))

    async def list_meetings(
        self, limit: int = 50, offset: int = 0
    ) -> list[MeetingListItem]:
        meetings = await self.storage.get_all_meetings(limit, offset)
        items = []
        for m in meetings:
            data = self.storage.deserialize_meeting(m)
            items.append(
                MeetingListItem(
                    id=data["id"],
                    title=data["title"],
                    status=data["status"],
                    audio_duration_seconds=data["audio_duration_seconds"],
                    word_count=data["word_count"],
                    meeting_type=data["meeting_type"],
                    created_at=data["created_at"],
                    completed_at=data["completed_at"],
                )
            )
        return items

    async def delete_meeting(self, meeting_id: str) -> bool:
        meeting = await self.storage.get_meeting(meeting_id)
        if meeting and meeting.audio_path:
            try:
                os.remove(meeting.audio_path)
            except FileNotFoundError:
                pass

        return await self.storage.delete_meeting(meeting_id)

    # Private Helpers 

    async def _save_audio(
        self, meeting_id: str, filename: str, content: bytes
    ) -> Path:
        validate_audio_file(filename, len(content))

        meeting_dir = Path(settings.upload_dir) / meeting_id
        meeting_dir.mkdir(parents=True, exist_ok=True)

        safe_name = Path(filename).name
        audio_path = meeting_dir / safe_name

        with open(audio_path, "wb") as f:
            f.write(content)

        logger.info(f"Ses dosyası kaydedildi: {audio_path}")
        return audio_path