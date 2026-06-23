import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


# ─── Result Model ─────────────────────────────────────────────────────────────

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
        dur = f"{self.duration:.1f}s" if self.duration else "?"
        return f"<TranscriptionResult words={self.word_count} lang={self.language} duration={dur}>"


# ─── Local Whisper Service ─────────────────────────────────────────────────────

class LocalWhisperService:
    """
    Tamamen yerel çalışan Whisper STT servisi. API key gerektirmez.
    Gereksinim: pip install openai-whisper torch

    Model boyutları (hız/kalite dengesi):
        tiny   (39M)  → en hızlı, düşük doğruluk
        base   (74M)  → dengeli (varsayılan)
        small  (244M) → daha iyi doğruluk
        medium (769M) → yüksek doğruluk, yavaş
        large  (1.5G) → en iyi doğruluk, çok yavaş (GPU önerilir)
    """

    def __init__(self):
        from config import settings

        try:
            import whisper
            self._whisper = whisper
        except ImportError:
            raise RuntimeError(
                "whisper paketi yüklü değil. Şunu çalıştır:\n"
                "  pip install openai-whisper torch"
            )

        self.model_name = settings.whisper_local_model
        logger.info(f"Yerel Whisper modeli yükleniyor: {self.model_name}")
        logger.info("İlk çalıştırmada model otomatik indirilir (internet gerekir, ~tek seferlik)")

        self.model = self._whisper.load_model(self.model_name)
        logger.info(f"✅ Yerel Whisper hazır — model: {self.model_name}")

    async def transcribe(self, audio_path: str) -> TranscriptionResult:
        import asyncio

        path = Path(audio_path)
        if not path.exists():
            raise FileNotFoundError(f"Ses dosyası bulunamadı: {audio_path}")

        logger.info(f"Transkripsiyon başlıyor: {path.name}")

        # CPU/GPU-bound işlemi thread pool'da çalıştır (event loop'u bloklamasın)
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self.model.transcribe(
                audio_path,
                verbose=False,
                task="transcribe",
                fp16=False,  # CPU'da fp16 desteklenmez, GPU varsa True yapılabilir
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
            f"✅ Transkripsiyon tamamlandı: {result.word_count} kelime, "
            f"dil={result.language}"
        )
        return result


# ─── Factory ──────────────────────────────────────────────────────────────────

_whisper_service: Optional[LocalWhisperService] = None


def get_whisper_singleton() -> LocalWhisperService:
    """
    Whisper modelini tek sefer yükler, sonraki çağrılarda aynı instance'ı döner.
    (Model yükleme yavaş olduğu için her istekte yeniden yüklemeyi önler.)
    """
    global _whisper_service
    if _whisper_service is None:
        _whisper_service = LocalWhisperService()
    return _whisper_service