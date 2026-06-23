import os
import io
import logging
from pathlib import Path
from typing import Optional
import httpx

from config import settings

logger = logging.getLogger(__name__)


# Result Model 

class TranscriptionResult:
    def __init__(
        self,
        text: str,
        language: Optional[str] = None,
        duration: Optional[float] = None,
        segments: Optional[list] = None,
    ):
        self.text = text
        self.language = language
        self.duration = duration
        self.segments = segments or []
        self.word_count = len(text.split()) if text else 0

    def __repr__(self):
        return (
            f"<TranscriptionResult words={self.word_count} "
            f"lang={self.language} duration={self.duration:.1f}s>"
        )


# Base Class

class BaseWhisperService:
    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        raise NotImplementedError


# OpenAI Whisper API 

class OpenAIWhisperService(BaseWhisperService):
    """
    OpenAI Whisper API kullanarak ses dosyasını metne çevirir.
    Desteklenen formatlar: mp3, mp4, mpeg, mpga, m4a, wav, webm
    Max dosya boyutu: 25MB
    """

    def __init__(self):
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        except ImportError:
            raise RuntimeError("openai paketi yüklü değil: pip install openai")

        self.model = settings.whisper_model
        logger.info(f"OpenAI Whisper başlatıldı — model: {self.model}")

    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        path = Path(audio_path)

        if not path.exists():
            raise FileNotFoundError(f"Ses dosyası bulunamadı: {audio_path}")

        file_size = path.stat().st_size
        logger.info(
            f"Transkripsiyon başlıyor: {path.name} "
            f"({file_size / 1024 / 1024:.2f} MB)"
        )

        try:
            with open(audio_path, "rb") as audio_file:
                response = await self.client.audio.transcriptions.create(
                    model=self.model,
                    file=audio_file,
                    response_format="verbose_json",  # segment bilgisi için
                    timestamp_granularities=["segment"],
                )

            duration = getattr(response, "duration", None)
            language = getattr(response, "language", None)
            segments = []

            if hasattr(response, "segments") and response.segments:
                segments = [
                    {
                        "start": seg.start,
                        "end": seg.end,
                        "text": seg.text.strip(),
                    }
                    for seg in response.segments
                ]

            result = TranscriptionResult(
                text=response.text.strip(),
                language=language,
                duration=duration,
                segments=segments,
            )

            logger.info(
                f"Transkripsiyon tamamlandı: {result.word_count} kelime, "
                f"dil={result.language}"
            )
            return result

        except Exception as e:
            logger.error(f"OpenAI Whisper hatası: {e}")
            raise


#  Local Whisper

class LocalWhisperService(BaseWhisperService):
    """
    Yerel Whisper modeli ile transkripsiyon yapar.
    Gereksinim: pip install openai-whisper
    Model boyutları: tiny (39M) | base (74M) | small (244M) | medium (769M) | large (1.5G)
    """

    def __init__(self):
        try:
            import whisper
            self._whisper = whisper
        except ImportError:
            raise RuntimeError(
                "whisper paketi yüklü değil: pip install openai-whisper"
            )

        model_name = settings.whisper_local_model
        logger.info(f"Yerel Whisper modeli yükleniyor: {model_name}")
        self.model = self._whisper.load_model(model_name)
        logger.info("Yerel Whisper hazır")

    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        import asyncio

        path = Path(audio_path)
        if not path.exists():
            raise FileNotFoundError(f"Ses dosyası bulunamadı: {audio_path}")

        logger.info(f"Yerel transkripsiyon başlıyor: {path.name}")

        # CPU-bound işlemi thread pool'da çalıştır
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.model.transcribe(
                audio_path,
                verbose=False,
                task="transcribe",
            ),
        )

        segments = [
            {
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"].strip(),
            }
            for seg in response.get("segments", [])
        ]

        result = TranscriptionResult(
            text=response["text"].strip(),
            language=response.get("language"),
            duration=segments[-1]["end"] if segments else None,
            segments=segments,
        )

        logger.info(
            f"Yerel transkripsiyon tamamlandı: {result.word_count} kelime"
        )
        return result


# Chunk-based Transcription 

class ChunkedWhisperService(OpenAIWhisperService):
    """
    25MB'ı aşan dosyalar için ses dosyasını parçalara bölerek transkripsiyon yapar.
    """

    CHUNK_DURATION_MS = 10 * 60 * 1000  # 10 dakika
    MAX_API_SIZE_MB = 24                 # Güvenli sınır

    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        from utils.audio import split_audio_chunks

        path = Path(audio_path)
        file_size_mb = path.stat().st_size / 1024 / 1024

        # Küçük dosyaları direkt gönder
        if file_size_mb <= self.MAX_API_SIZE_MB:
            return await super().transcribe(audio_path)

        logger.info(
            f"Büyük dosya tespit edildi ({file_size_mb:.1f} MB), "
            f"parçalara bölünüyor..."
        )

        chunks = split_audio_chunks(audio_path, self.CHUNK_DURATION_MS)
        all_segments = []
        full_text_parts = []
        total_duration = 0.0
        language = None

        try:
            for i, chunk_path in enumerate(chunks):
                logger.info(f"Parça {i+1}/{len(chunks)} işleniyor...")
                result = await super().transcribe(chunk_path)
                full_text_parts.append(result.text)

                if result.language:
                    language = result.language

                offset = total_duration
                for seg in result.segments:
                    all_segments.append({
                        "start": seg["start"] + offset,
                        "end": seg["end"] + offset,
                        "text": seg["text"],
                    })

                if result.duration:
                    total_duration += result.duration

        finally:
            # Geçici chunk dosyalarını temizle
            for chunk_path in chunks:
                try:
                    os.remove(chunk_path)
                except Exception:
                    pass

        final_result = TranscriptionResult(
            text=" ".join(full_text_parts),
            language=language,
            duration=total_duration,
            segments=all_segments,
        )

        logger.info(
            f"Chunked transkripsiyon tamamlandı: "
            f"{final_result.word_count} kelime, {len(chunks)} parça"
        )
        return final_result


# Factory 

def get_whisper_service() -> BaseWhisperService:
    """
    Ayarlara göre doğru Whisper servisini döndürür.
    USE_LOCAL_WHISPER=true → LocalWhisperService
    USE_LOCAL_WHISPER=false → ChunkedWhisperService (OpenAI API + büyük dosya desteği)
    """
    if settings.use_local_whisper:
        logger.info("Whisper servisi: LOCAL")
        return LocalWhisperService()

    logger.info("Whisper servisi: OpenAI API (chunked)")
    return ChunkedWhisperService()


# Singleton instance
_whisper_service: Optional[BaseWhisperService] = None


def get_whisper_singleton() -> BaseWhisperService:
    global _whisper_service
    if _whisper_service is None:
        _whisper_service = get_whisper_service()
    return _whisper_service