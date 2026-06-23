import json
import logging
import httpx
from typing import Optional
from config import settings
from models.schemas import (
    SummaryResult, ActionItem, KeyPoint, Decision, Participant
)

logger = logging.getLogger(__name__)


# ─── Prompts ──────────────────────────────────────────────────────────────────

SYSTEM_PROMPT_TR = """Sen profesyonel bir toplantı asistanısın.
Verilen toplantı transkripsiyonunu analiz ederek yapılandırılmış bir özet çıkarırsın.
SADECE geçerli JSON döndür, başka hiçbir şey yazma. Açıklama, yorum veya markdown ekleme."""

SYSTEM_PROMPT_EN = """You are a professional meeting assistant.
Analyze the given meeting transcript and extract a structured summary.
Return ONLY valid JSON, nothing else. No explanation, no markdown."""


def build_user_prompt(transcript: str, language: str = "tr") -> str:
    lang_instruction = (
        "Tüm çıktıları Türkçe yaz." if language == "tr"
        else "Write all outputs in English."
    )

    return f"""{lang_instruction}

Aşağıdaki toplantı transkripsiyonunu analiz et ve SADECE şu JSON yapısında döndür:

{{
  "summary": "Toplantının 3-5 cümlelik genel özeti",
  "meeting_type": "toplantı türü",
  "key_points": [
    {{"id": 1, "point": "Ana konu veya karar", "category": "kategori"}}
  ],
  "action_items": [
    {{"id": 1, "task": "Görev açıklaması", "assignee": null, "due_date": null, "priority": "medium"}}
  ],
  "participants": [
    {{"name": "Katılımcı adı", "role": null, "speaking_time_percent": null}}
  ],
  "decisions": [
    {{"id": 1, "decision": "Alınan karar", "made_by": null}}
  ]
}}

Transkript:
\"\"\"
{transcript}
\"\"\"

Kurallar:
- Sadece geçerli JSON döndür, başına/sonuna hiçbir şey ekleme
- key_points: en az 2, en fazla 8 madde
- priority değeri sadece: high, medium, low olabilir
- Bilgi yoksa null kullan, alanı silme
"""


# ─── Base Class ───────────────────────────────────────────────────────────────

class BaseLLMService:
    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        raise NotImplementedError

    def _parse_response(self, raw: str) -> SummaryResult:
        clean = raw.strip()

        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:-1]) if len(lines) > 2 else clean

        if not clean.startswith("{"):
            start = clean.find("{")
            end = clean.rfind("}")
            if start != -1 and end != -1:
                clean = clean[start:end + 1]

        try:
            data = json.loads(clean)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse hatası: {e}\nRaw (ilk 500 karakter): {raw[:500]}")
            raise ValueError(
                f"Model geçersiz JSON döndürdü. Daha küçük transkript deneyin "
                f"veya farklı bir model kullanın. Hata: {e}"
            )

        # ── Güvenli string alma ──────────────────────────────────────────────
        def safe_str(value) -> str:
            """None/sayı/boş gelirse boş string'e çevirir, asla None döndürmez."""
            if value is None:
                return ""
            return str(value).strip()

        def has_content(value) -> bool:
            return bool(safe_str(value))

        # ── Key Points ────────────────────────────────────────────────────────
        key_points = []
        for i, kp in enumerate(data.get("key_points", []) or []):
            if not isinstance(kp, dict):
                continue
            point_text = safe_str(kp.get("point"))
            if not point_text:
                logger.warning(f"Boş key_point atlandı: {kp}")
                continue
            key_points.append(KeyPoint(
                id=kp.get("id", i + 1),
                point=point_text,
                category=kp.get("category") or None,
            ))

        # ── Action Items ──────────────────────────────────────────────────────
        action_items = []
        for i, ai in enumerate(data.get("action_items", []) or []):
            if not isinstance(ai, dict):
                continue
            task_text = safe_str(ai.get("task"))
            if not task_text:
                logger.warning(f"Boş action_item atlandı: {ai}")
                continue
            priority = ai.get("priority") or "medium"
            if priority not in ("high", "medium", "low"):
                priority = "medium"
            action_items.append(ActionItem(
                id=ai.get("id", i + 1),
                task=task_text,
                assignee=ai.get("assignee") or None,
                due_date=ai.get("due_date") or None,
                priority=priority,
            ))

        # ── Participants ──────────────────────────────────────────────────────
        participants = []
        for p in (data.get("participants", []) or []):
            if not isinstance(p, dict):
                continue
            name_text = safe_str(p.get("name"))
            if not name_text:
                logger.warning(f"İsimsiz katılımcı atlandı: {p}")
                continue
            participants.append(Participant(
                name=name_text,
                role=p.get("role") or None,
                speaking_time_percent=p.get("speaking_time_percent"),
            ))

        # ── Decisions ─────────────────────────────────────────────────────────
        decisions = []
        for i, d in enumerate(data.get("decisions", []) or []):
            if not isinstance(d, dict):
                continue
            decision_text = safe_str(d.get("decision"))
            if not decision_text:
                logger.warning(f"Boş decision atlandı: {d}")
                continue
            decisions.append(Decision(
                id=d.get("id", i + 1),
                decision=decision_text,
                made_by=d.get("made_by") or None,
            ))

        return SummaryResult(
            summary=safe_str(data.get("summary")) or "Özet oluşturulamadı.",
            key_points=key_points,
            action_items=action_items,
            participants=participants,
            decisions=decisions,
            meeting_type=data.get("meeting_type") or None,
        )


# ─── Ollama (Yerel LLM) ────────────────────────────────────────────────────────

class OllamaLLMService(BaseLLMService):
    """
    Ollama üzerinden yerel LLM çağrısı yapar. API key gerektirmez.
    Bilgisayarında `ollama serve` çalışıyor ve model indirilmiş olmalı:
        ollama pull gemma2:2b
    """

    def __init__(self):
        self.host = settings.ollama_host.rstrip("/")
        self.model = settings.ollama_model
        self.timeout = httpx.Timeout(600.0, connect=10.0)  # küçük modeller bile yavaş olabilir
        logger.info(f"Ollama LLM başlatıldı — model: {self.model} @ {self.host}")

    async def check_connection(self) -> bool:
        """Ollama servisinin ayakta olup olmadığını ve modelin mevcut olduğunu kontrol eder."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.host}/api/tags")
                resp.raise_for_status()
                models = [m["name"] for m in resp.json().get("models", [])]
                # "gemma2:2b" hem tam isim hem prefix eşleşmesi kontrol et
                found = any(self.model in m for m in models)
                if not found:
                    logger.warning(
                        f"⚠️ Model '{self.model}' Ollama'da bulunamadı. "
                        f"Mevcut modeller: {models}. "
                        f"Çalıştır: ollama pull {self.model}"
                    )
                return found
        except Exception as e:
            logger.error(f"Ollama bağlantı hatası: {e}")
            return False

    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        system = SYSTEM_PROMPT_TR if language == "tr" else SYSTEM_PROMPT_EN
        user = build_user_prompt(transcript, language)

        logger.info(f"Ollama özet isteği gönderiliyor — model: {self.model}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.host}/api/chat",
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user},
                        ],
                        "format": "json",
                        "stream": False,
                        "options": {
                            "temperature": 0.3,
                            "num_ctx": 8192,  # gemma2:2b context penceresi
                        },
                    },
                )
                response.raise_for_status()
                data = response.json()

        except httpx.ConnectError:
            raise RuntimeError(
                f"Ollama'ya bağlanılamadı ({self.host}). "
                f"'ollama serve' çalışıyor mu kontrol et."
            )
        except httpx.TimeoutException:
            raise RuntimeError(
                "Ollama isteği zaman aşımına uğradı. "
                "Transkript çok uzun olabilir veya model çok yavaş çalışıyor."
            )

        raw = data.get("message", {}).get("content", "")
        if not raw:
            raise ValueError("Ollama boş yanıt döndürdü")

        logger.info("Ollama yanıtı alındı, parse ediliyor...")
        return self._parse_response(raw)


# ─── Long Transcript Handler ──────────────────────────────────────────────────

class LongTranscriptLLMService(BaseLLMService):
    """
    gemma2:2b context penceresi sınırlı olduğu için uzun transkriptleri
    chunk'lara bölüp her birini özetler, sonra meta-özet çıkarır.
    """

    # gemma2:2b ~8K context'e sahip; güvenli pay bırak
    MAX_CHARS = 6_000

    def __init__(self, base_service: BaseLLMService):
        self.base = base_service

    async def check_connection(self) -> bool:
        if hasattr(self.base, "check_connection"):
            return await self.base.check_connection()
        return True

    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        if len(transcript) <= self.MAX_CHARS:
            return await self.base.summarize(transcript, language)

        logger.info(
            f"Uzun transkript ({len(transcript)} karakter), "
            f"{self.MAX_CHARS} karakterlik parçalara bölünüyor..."
        )

        chunks = self._split_transcript(transcript)
        chunk_summaries = []

        for i, chunk in enumerate(chunks):
            logger.info(f"Parça {i + 1}/{len(chunks)} özetleniyor...")
            result = await self.base.summarize(chunk, language)
            chunk_summaries.append(result.summary)

        combined = "\n\n".join(
            f"[Bölüm {i + 1}]: {s}" for i, s in enumerate(chunk_summaries)
        )
        meta_transcript = (
            f"Bu, uzun bir toplantının bölüm bölüm özetidir. "
            f"Bunları birleştirerek genel bir özet çıkar:\n\n{combined}"
        )

        logger.info("Meta-özet oluşturuluyor...")
        return await self.base.summarize(meta_transcript, language)

    def _split_transcript(self, transcript: str) -> list[str]:
        words = transcript.split()
        chunk_word_count = self.MAX_CHARS // 6
        return [
            " ".join(words[i:i + chunk_word_count])
            for i in range(0, len(words), chunk_word_count)
        ]


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_llm_service() -> BaseLLMService:
    """Tek sağlayıcı: Ollama (yerel, ücretsiz, key gerektirmez)."""
    base = OllamaLLMService()
    return LongTranscriptLLMService(base)