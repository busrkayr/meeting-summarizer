import logging
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from services.storage_service import get_db
from services.meeting_service import MeetingService
from models.schemas import MeetingResponse, APIResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/transcribe", tags=["Transcribe"])


@router.post("/upload", response_model=MeetingResponse, summary="Ses yükle ve işle")
async def upload_and_process(
    file: UploadFile = File(..., description="Ses dosyası (mp3, wav, m4a, webm...)"),
    title: str = Form(default="", description="Toplantı başlığı"),
    language: str = Form(default="tr", description="Özet dili: tr | en"),
    db: AsyncSession = Depends(get_db),
):
    """
    Ses dosyasını yükler, transkripsiyon + özet işlemini sırayla çalıştırır.
    Tüm pipeline tek endpoint'te tamamlanır.
    """
    content = await file.read()
    filename = file.filename or "recording.mp3"
    meeting_title = title.strip() or None

    logger.info(
        f"Upload isteği: {filename} "
        f"({len(content) / 1024 / 1024:.2f} MB) "
        f"lang={language}"
    )

    try:
        service = MeetingService(db)
        result = await service.upload_and_transcribe(
            file_content=content,
            filename=filename,
            title=meeting_title,
            language=language,
        )
        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Upload hatası: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"İşlem hatası: {str(e)}")


@router.post(
    "/{meeting_id}/run",
    response_model=MeetingResponse,
    summary="Mevcut toplantıyı transkribe et",
)
async def transcribe_existing(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Daha önce yüklenen ama henüz transkribe edilmemiş
    bir toplantı için transkripsiyon başlatır.
    """
    try:
        service = MeetingService(db)
        result = await service.transcribe_only(meeting_id)
        return result

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Transkripsiyon hatası [{meeting_id}]: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/{meeting_id}/transcript",
    response_model=APIResponse,
    summary="Transkript metnini getir",
)
async def get_transcript(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Sadece ham transkript metnini döndürür."""
    try:
        service = MeetingService(db)
        meeting = await service.get_meeting(meeting_id)

        if not meeting.transcript:
            raise HTTPException(
                status_code=404,
                detail="Bu toplantı için henüz transkript yok",
            )

        return APIResponse(
            success=True,
            message="Transkript başarıyla alındı",
            data={
                "meeting_id": meeting_id,
                "transcript": meeting.transcript,
                "language": meeting.transcript_language,
                "word_count": meeting.word_count,
                "duration_seconds": meeting.audio_duration_seconds,
            },
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))