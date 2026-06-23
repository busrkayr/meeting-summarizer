import json
import logging
from typing import Any, Optional
from datetime import datetime

from models.schemas import (
    MeetingResponse,
    MeetingListItem,
    ActionItem,
    KeyPoint,
    Decision,
    Participant,
    MeetingStatus,
)

logger = logging.getLogger(__name__)


#  Meeting Response Builder 

def build_meeting_response(data: dict) -> MeetingResponse:
    """
    StorageService.deserialize_meeting() çıktısını
    MeetingResponse Pydantic modeline dönüştürür.
    """

    def parse_list(raw, model_class):
        if not raw:
            return []
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except json.JSONDecodeError:
                return []
        return [model_class(**item) for item in raw]

    return MeetingResponse(
        id=data["id"],
        title=data["title"],
        status=data["status"],
        audio_filename=data.get("audio_filename"),
        audio_duration_seconds=data.get("audio_duration_seconds"),
        audio_size_bytes=data.get("audio_size_bytes"),
        transcript=data.get("transcript"),
        transcript_language=data.get("transcript_language"),
        word_count=data.get("word_count"),
        summary=data.get("summary"),
        meeting_type=data.get("meeting_type"),
        key_points=parse_list(data.get("key_points"), KeyPoint),
        action_items=parse_list(data.get("action_items"), ActionItem),
        participants=parse_list(data.get("participants"), Participant),
        decisions=parse_list(data.get("decisions"), Decision),
        error_message=data.get("error_message"),
        created_at=data.get("created_at"),
        updated_at=data.get("updated_at"),
        completed_at=data.get("completed_at"),
    )


# Duration Formatter 

def format_duration(seconds: Optional[float]) -> str:
    """
    Saniyeyi okunabilir formata çevirir.
    örn: 3750 → "1s 2d 30sn"
    """
    if seconds is None:
        return "—"

    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}s {minutes}d {secs}sn"
    elif minutes > 0:
        return f"{minutes}d {secs}sn"
    else:
        return f"{secs}sn"


#  File Size Formatter 

def format_file_size(size_bytes: Optional[int]) -> str:
    if not size_bytes:
        return "—"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / 1024 / 1024:.1f} MB"


#  Safe JSON Parse 

def safe_json_parse(raw: Any, default=None):
    if raw is None:
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        logger.warning(f"JSON parse edilemedi: {str(raw)[:100]}")
        return default


# Truncate Text 

def truncate_text(text: str, max_chars: int = 200, suffix: str = "...") -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0] + suffix


# Priority Badge 

PRIORITY_LABELS = {
    "high":   {"tr": "Yüksek", "en": "High"},
    "medium": {"tr": "Orta",   "en": "Medium"},
    "low":    {"tr": "Düşük",  "en": "Low"},
}

def get_priority_label(priority: str, lang: str = "tr") -> str:
    return PRIORITY_LABELS.get(priority, {}).get(lang, priority.capitalize())


# Status Label 

STATUS_LABELS = {
    MeetingStatus.PENDING:       {"tr": "Bekliyor",         "en": "Pending"},
    MeetingStatus.TRANSCRIBING:  {"tr": "Transkribe ediliyor", "en": "Transcribing"},
    MeetingStatus.SUMMARIZING:   {"tr": "Özetleniyor",      "en": "Summarizing"},
    MeetingStatus.COMPLETED:     {"tr": "Tamamlandı",       "en": "Completed"},
    MeetingStatus.FAILED:        {"tr": "Hata",             "en": "Failed"},
}

def get_status_label(status: MeetingStatus, lang: str = "tr") -> str:
    return STATUS_LABELS.get(status, {}).get(lang, status.value)