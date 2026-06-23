import os
import logging
import tempfile
from pathlib import Path
from typing import List, Optional

from config import settings

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {
    ".mp3", ".mp4", ".mpeg", ".mpga",
    ".m4a", ".wav", ".webm", ".ogg", ".flac"
}


#  Validation 

def validate_audio_file(filename: str, size_bytes: int) -> None:
    """Dosya formatı ve boyutunu doğrular."""
    suffix = Path(filename).suffix.lower()

    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Desteklenmeyen format: '{suffix}'. "
            f"Desteklenenler: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )

    if size_bytes > settings.max_file_size_bytes:
        mb = size_bytes / 1024 / 1024
        raise ValueError(
            f"Dosya çok büyük: {mb:.1f} MB "
            f"(Maksimum: {settings.max_file_size_mb} MB)"
        )

    if size_bytes == 0:
        raise ValueError("Dosya boş")


# Duration 

def get_audio_duration(audio_path: str) -> Optional[float]:
    """
    Ses dosyasının süresini saniye cinsinden döndürür.
    pydub yoksa None döner.
    """
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(audio_path)
        duration = len(audio) / 1000.0
        logger.debug(f"Ses süresi: {duration:.1f}s — {audio_path}")
        return duration
    except ImportError:
        logger.warning("pydub yüklü değil, süre hesaplanamadı")
        return None
    except Exception as e:
        logger.warning(f"Süre hesaplama hatası: {e}")
        return None


#  Format Conversion 

def convert_to_mp3(audio_path: str, output_path: Optional[str] = None) -> str:
    """
    Ses dosyasını MP3 formatına dönüştürür.
    Whisper API'nin en iyi desteklediği format MP3'tür.
    """
    try:
        from pydub import AudioSegment
    except ImportError:
        raise RuntimeError("pydub yüklü değil: pip install pydub")

    src = Path(audio_path)

    if src.suffix.lower() == ".mp3":
        return audio_path

    if output_path is None:
        output_path = str(src.with_suffix(".mp3"))

    logger.info(f"Format dönüştürülüyor: {src.suffix} → .mp3")
    audio = AudioSegment.from_file(audio_path)
    audio.export(output_path, format="mp3", bitrate="128k")
    logger.info(f"Dönüştürme tamamlandı: {output_path}")
    return output_path


# Chunking 

def split_audio_chunks(
    audio_path: str,
    chunk_duration_ms: int = 10 * 60 * 1000,  # 10 dakika
) -> List[str]:
    """
    Ses dosyasını belirli süre uzunluğunda parçalara böler.
    Büyük dosyaları Whisper API limitine sığdırmak için kullanılır.
    Geçici dosyalar oluşturur — çağıran taraf temizlemekten sorumludur.
    """
    try:
        from pydub import AudioSegment
    except ImportError:
        raise RuntimeError("pydub yüklü değil: pip install pydub")

    logger.info(f"Ses dosyası parçalanıyor: {audio_path}")
    audio = AudioSegment.from_file(audio_path)
    total_ms = len(audio)
    chunk_paths = []

    src = Path(audio_path)
    tmp_dir = tempfile.mkdtemp(prefix="meeting_chunks_")

    start_ms = 0
    index = 0

    while start_ms < total_ms:
        end_ms = min(start_ms + chunk_duration_ms, total_ms)
        chunk = audio[start_ms:end_ms]

        chunk_path = os.path.join(tmp_dir, f"chunk_{index:03d}.mp3")
        chunk.export(chunk_path, format="mp3", bitrate="128k")
        chunk_paths.append(chunk_path)

        duration_sec = (end_ms - start_ms) / 1000
        logger.debug(
            f"Parça {index + 1}: "
            f"{start_ms/1000:.0f}s – {end_ms/1000:.0f}s "
            f"({duration_sec:.0f}s)"
        )

        start_ms = end_ms
        index += 1

    logger.info(f"{len(chunk_paths)} parça oluşturuldu → {tmp_dir}")
    return chunk_paths


#  Audio Info 

def get_audio_info(audio_path: str) -> dict:
    """Ses dosyası hakkında detaylı bilgi döndürür."""
    path = Path(audio_path)

    info = {
        "filename": path.name,
        "format": path.suffix.lower().lstrip("."),
        "size_bytes": path.stat().st_size if path.exists() else 0,
        "size_mb": round(path.stat().st_size / 1024 / 1024, 2) if path.exists() else 0,
        "duration_seconds": None,
        "channels": None,
        "sample_rate": None,
        "frame_rate": None,
    }

    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(audio_path)
        info["duration_seconds"] = round(len(audio) / 1000.0, 2)
        info["channels"] = audio.channels
        info["sample_rate"] = audio.frame_rate
        info["frame_rate"] = audio.frame_rate
    except Exception as e:
        logger.debug(f"Detaylı ses bilgisi alınamadı: {e}")

    return info


# Noise Check 

def is_silent_audio(audio_path: str, silence_threshold_db: float = -50.0) -> bool:
    """
    Ses dosyasının tamamen sessiz olup olmadığını kontrol eder.
    Boş kayıtları erken yakalamak için kullanılır.
    """
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(audio_path)
        return audio.dBFS < silence_threshold_db
    except Exception:
        return False