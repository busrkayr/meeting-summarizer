import logging
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession

from services.storage_service import get_db
from services.meeting_service import MeetingService
from models.schemas import MeetingResponse, APIResponse, SummarizeRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/summarize", tags=["Summarize"])


@router.post(
    "/run",
    response_model=MeetingResponse,
    summary="Transkriptten özet çıkar",
)
async def summarize_meeting(
    request: SummarizeRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Mevcut transkripti LLM ile analiz eder.
    Özet, ana noktalar, aksiyon maddeleri ve kararlar çıkarır.
    """
    try:
        service = MeetingService(db)
        result = await service.summarize_only(
            meeting_id=request.meeting_id,
            language=request.language or "tr",
        )
        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(
            f"Özet hatası [{request.meeting_id}]: {e}", exc_info=True
        )
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/text",
    response_model=APIResponse,
    summary="Ham metin özetle (toplantı kaydı olmadan)",
)
async def summarize_raw_text(
    text: str = Body(..., embed=True, description="Özetlenecek metin"),
    language: str = Body(default="tr", embed=True),
    db: AsyncSession = Depends(get_db),
):
    """
    Ses dosyası olmadan direkt metin kabul eder ve özetler.
    Manuel transkript yapıştırmak için kullanılabilir.
    """
    if not text or len(text.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="Metin çok kısa (minimum 50 karakter)",
        )

    if len(text) > 500_000:
        raise HTTPException(
            status_code=400,
            detail="Metin çok uzun (maksimum 500.000 karakter)",
        )

    try:
        # Geçici toplantı kaydı oluştur
        from services.storage_service import StorageService
        from services.llm_service import get_llm_service

        storage = StorageService(db)
        meeting = await storage.create_meeting(title="Manuel Metin Özeti")

        llm = get_llm_service()
        result = await llm.summarize(text.strip(), language=language)

        await storage.update_transcript(
            meeting_id=meeting.id,
            transcript=text.strip(),
            word_count=len(text.split()),
        )
        updated = await storage.update_summary(meeting.id, result)

        return APIResponse(
            success=True,
            message="Özet başarıyla oluşturuldu",
            data={
                "meeting_id": meeting.id,
                "summary": result.summary,
                "key_points": [kp.model_dump() for kp in result.key_points],
                "action_items": [ai.model_dump() for ai in result.action_items],
                "participants": [p.model_dump() for p in result.participants],
                "decisions": [d.model_dump() for d in result.decisions],
                "meeting_type": result.meeting_type,
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ham metin özet hatası: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/{meeting_id}/actions",
    response_model=APIResponse,
    summary="Sadece aksiyon maddelerini getir",
)
async def get_action_items(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Bir toplantının aksiyon maddelerini döndürür."""
    try:
        service = MeetingService(db)
        meeting = await service.get_meeting(meeting_id)

        if not meeting.action_items:
            raise HTTPException(
                status_code=404,
                detail="Bu toplantı için aksiyon maddesi bulunamadı",
            )

        return APIResponse(
            success=True,
            message="Aksiyon maddeleri alındı",
            data={
                "meeting_id": meeting_id,
                "action_items": [
                    ai.model_dump() for ai in meeting.action_items
                ],
                "total": len(meeting.action_items),
            },
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/{meeting_id}/export",
    response_model=APIResponse,
    summary="Özeti dışa aktar (markdown formatında)",
)
async def export_summary(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Toplantı özetini markdown formatında döndürür."""
    try:
        service = MeetingService(db)
        meeting = await service.get_meeting(meeting_id)

        if not meeting.summary:
            raise HTTPException(
                status_code=404,
                detail="Bu toplantı için özet bulunamadı",
            )

        md = _build_markdown(meeting)

        return APIResponse(
            success=True,
            message="Markdown export hazır",
            data={"meeting_id": meeting_id, "markdown": md},
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _build_markdown(meeting: MeetingResponse) -> str:
    lines = [
        f"# 📋 {meeting.title}",
        "",
        f"**Tür:** {meeting.meeting_type or '—'}  ",
        f"**Tarih:** {meeting.created_at.strftime('%d.%m.%Y %H:%M') if meeting.created_at else '—'}  ",
        f"**Süre:** {meeting.audio_duration_seconds or '—'}  ",
        f"**Kelime Sayısı:** {meeting.word_count or '—'}",
        "",
        "---",
        "",
        "## 📝 Özet",
        "",
        meeting.summary or "",
        "",
    ]

    if meeting.key_points:
        lines += ["## 🔑 Ana Noktalar", ""]
        for kp in meeting.key_points:
            cat = f" _{kp.category}_" if kp.category else ""
            lines.append(f"- {kp.point}{cat}")
        lines.append("")

    if meeting.action_items:
        lines += ["## ✅ Aksiyon Maddeleri", ""]
        for ai in meeting.action_items:
            assignee = f" → **{ai.assignee}**" if ai.assignee else ""
            due = f" _(Tarih: {ai.due_date})_" if ai.due_date else ""
            priority = f" [{ai.priority.upper()}]"
            lines.append(f"- [ ] {ai.task}{assignee}{due}{priority}")
        lines.append("")

    if meeting.decisions:
        lines += ["## 🏛️ Alınan Kararlar", ""]
        for d in meeting.decisions:
            by = f" _(_{d.made_by}_)_" if d.made_by else ""
            lines.append(f"- {d.decision}{by}")
        lines.append("")

    if meeting.participants:
        lines += ["## 👥 Katılımcılar", ""]
        for p in meeting.participants:
            role = f" — {p.role}" if p.role else ""
            lines.append(f"- {p.name}{role}")
        lines.append("")

    if meeting.transcript:
        lines += [
            "---",
            "",
            "## 🎙️ Transkript",
            "",
            meeting.transcript,
        ]

    return "\n".join(lines)