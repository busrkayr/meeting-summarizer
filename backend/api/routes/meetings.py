import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from services.storage_service import get_db
from services.meeting_service import MeetingService
from models.schemas import (
    MeetingResponse,
    MeetingListItem,
    MeetingUpdate,
    APIResponse,
    ProcessingStatus,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/meetings", tags=["Meetings"])


@router.get(
    "/",
    response_model=list[MeetingListItem],
    summary="Tüm toplantıları listele",
)
async def list_meetings(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    service = MeetingService(db)
    return await service.list_meetings(limit=limit, offset=offset)


@router.get(
    "/{meeting_id}",
    response_model=MeetingResponse,
    summary="Toplantı detayını getir",
)
async def get_meeting(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    try:
        service = MeetingService(db)
        return await service.get_meeting(meeting_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/{meeting_id}/status",
    response_model=ProcessingStatus,
    summary="İşlem durumunu sorgula",
)
async def get_meeting_status(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Polling için hafif endpoint — sadece durum bilgisi döner."""
    try:
        service = MeetingService(db)
        meeting = await service.get_meeting(meeting_id)

        messages = {
            "pending":      "Dosya bekleniyor...",
            "transcribing": "Ses metne dönüştürülüyor...",
            "summarizing":  "Özet çıkarılıyor...",
            "completed":    "İşlem tamamlandı ✅",
            "failed":       "Hata oluştu ❌",
        }

        return ProcessingStatus(
            meeting_id=meeting_id,
            status=meeting.status,
            progress_message=messages.get(meeting.status.value, ""),
            error=meeting.error_message,
        )

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch(
    "/{meeting_id}",
    response_model=MeetingResponse,
    summary="Toplantı bilgisini güncelle",
)
async def update_meeting(
    meeting_id: str,
    update: MeetingUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Şu an sadece başlık güncellemesini destekler."""
    try:
        from services.storage_service import StorageService
        storage = StorageService(db)
        meeting = await storage.get_meeting(meeting_id)

        if not meeting:
            raise HTTPException(status_code=404, detail="Toplantı bulunamadı")

        if update.title:
            meeting.title = update.title
            await db.commit()
            await db.refresh(meeting)

        from utils.helpers import build_meeting_response
        return build_meeting_response(storage.deserialize_meeting(meeting))

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/{meeting_id}",
    response_model=APIResponse,
    summary="Toplantıyı sil",
)
async def delete_meeting(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    try:
        service = MeetingService(db)
        deleted = await service.delete_meeting(meeting_id)

        if not deleted:
            raise HTTPException(status_code=404, detail="Toplantı bulunamadı")

        return APIResponse(
            success=True,
            message="Toplantı silindi",
            data={"meeting_id": meeting_id},
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))