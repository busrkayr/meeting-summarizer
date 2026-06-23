import json
import logging
from typing import Optional
from config import settings
from models.schemas import (
    SummaryResult, ActionItem, KeyPoint, Decision, Participant
)

logger = logging.getLogger(__name__)


# Prompts 

SYSTEM_PROMPT_TR = """Sen profesyonel bir toplantı asistanısın. 
Verilen toplantı transkripsiyonunu analiz ederek yapılandırılmış bir özet çıkarırsın.
SADECE geçerli JSON döndür, başka hiçbir şey yazma.
"""

SYSTEM_PROMPT_EN = """You are a professional meeting assistant.
Analyze the given meeting transcript and extract a structured summary.
Return ONLY valid JSON, nothing else.
"""

def build_user_prompt(transcript: str, language: str = "tr") -> str:
    lang_instruction = (
        "Tüm çıktıları Türkçe yaz." if language == "tr"
        else "Write all outputs in English."
    )

    return f"""
{lang_instruction}

Aşağıdaki toplantı transkripsiyonunu analiz et ve JSON formatında döndür:

<transcript>
{transcript}
</transcript>

Döndürmen gereken JSON yapısı:
{{
  "summary": "Toplantının 3-5 cümlelik genel özeti",
  "meeting_type": "toplantı türü (ör: haftalık ekip, proje planlama, müşteri görüşmesi, strateji, vb.)",
  "key_points": [
    {{"id": 1, "point": "Ana konu veya karar", "category": "kategori (ör: teknik, finans, pazarlama)"}}
  ],
  "action_items": [
    {{
      "id": 1,
      "task": "Yapılacak görev açıklaması",
      "assignee": "Sorumlu kişi adı veya null",
      "due_date": "Tarih veya null",
      "priority": "high | medium | low"
    }}
  ],
  "participants": [
    {{
      "name": "Katılımcı adı",
      "role": "Rolü veya null",
      "speaking_time_percent": null
    }}
  ],
  "decisions": [
    {{
      "id": 1,
      "decision": "Alınan karar",
      "made_by": "Kararı alan kişi veya null"
    }}
  ]
}}

Kurallar:
- key_points: En az 3, en fazla 10 madde
- action_items: Transkripsionda geçen TÜM görevleri çıkar
- participants: Konuşmada adı geçen veya konuşan herkesi listele
- decisions: Sadece net olarak alınan kararları listele
- JSON dışında HİÇBİR şey yazma
"""


# Base Class

class BaseLLMService:
    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        raise NotImplementedError

    def _parse_response(self, raw: str) -> SummaryResult:
        # JSON fence temizle
        clean = raw.strip()
        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:-1]) if len(lines) > 2 else clean

        try:
            data = json.loads(clean)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse hatası: {e}\nRaw: {raw[:300]}")
            raise ValueError(f"LLM geçersiz JSON döndürdü: {e}")

        key_points = [
            KeyPoint(
                id=kp.get("id", i + 1),
                point=kp.get("point", ""),
                category=kp.get("category"),
            )
            for i, kp in enumerate(data.get("key_points", []))
        ]

        action_items = [
            ActionItem(
                id=ai.get("id", i + 1),
                task=ai.get("task", ""),
                assignee=ai.get("assignee"),
                due_date=ai.get("due_date"),
                priority=ai.get("priority", "medium"),
            )
            for i, ai in enumerate(data.get("action_items", []))
        ]

        participants = [
            Participant(
                name=p.get("name", ""),
                role=p.get("role"),
                speaking_time_percent=p.get("speaking_time_percent"),
            )
            for p in data.get("participants", [])
        ]

        decisions = [
            Decision(
                id=d.get("id", i + 1),
                decision=d.get("decision", ""),
                made_by=d.get("made_by"),
            )
            for i, d in enumerate(data.get("decisions", []))
        ]

        return SummaryResult(
            summary=data.get("summary", ""),
            key_points=key_points,
            action_items=action_items,
            participants=participants,
            decisions=decisions,
            meeting_type=data.get("meeting_type"),
        )


# OpenAI 

class OpenAILLMService(BaseLLMService):
    def __init__(self):
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        except ImportError:
            raise RuntimeError("openai paketi yüklü değil")

        self.model = settings.llm_model
        logger.info(f"OpenAI LLM başlatıldı — model: {self.model}")

    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        system = SYSTEM_PROMPT_TR if language == "tr" else SYSTEM_PROMPT_EN
        user = build_user_prompt(transcript, language)

        logger.info(f"OpenAI özet isteği gönderiliyor — model: {self.model}")

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.3,
            max_tokens=4096,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        logger.info("OpenAI yanıtı alındı, parse ediliyor...")
        return self._parse_response(raw)


# Anthropic 

class AnthropicLLMService(BaseLLMService):
    def __init__(self):
        try:
            import anthropic
            self.client = anthropic.AsyncAnthropic(
                api_key=settings.anthropic_api_key
            )
        except ImportError:
            raise RuntimeError("anthropic paketi yüklü değil")

        self.model = settings.llm_model or "claude-sonnet-4-20250514"
        logger.info(f"Anthropic LLM başlatıldı — model: {self.model}")

    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        system = SYSTEM_PROMPT_TR if language == "tr" else SYSTEM_PROMPT_EN
        user = build_user_prompt(transcript, language)

        logger.info(f"Anthropic özet isteği gönderiliyor — model: {self.model}")

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system,
            messages=[{"role": "user", "content": user}],
            temperature=0.3,
        )

        raw = response.content[0].text
        logger.info("Anthropic yanıtı alındı, parse ediliyor...")
        return self._parse_response(raw)


# Long Transcript Handler 

class LongTranscriptLLMService(BaseLLMService):
    """
    Çok uzun transkripsiyonlar için önce chunk'lara böler,
    her chunk için özet çıkarır, sonra meta-özet yapar.
    """

    MAX_CHARS = 12_000  # ~3000 token

    def __init__(self, base_service: BaseLLMService):
        self.base = base_service

    async def summarize(
        self, transcript: str, language: str = "tr"
    ) -> SummaryResult:
        if len(transcript) <= self.MAX_CHARS:
            return await self.base.summarize(transcript, language)

        logger.info(
            f"Uzun transkripsiyon ({len(transcript)} karakter), "
            f"chunk'lara bölünüyor..."
        )

        chunks = self._split_transcript(transcript)
        chunk_summaries = []

        for i, chunk in enumerate(chunks):
            logger.info(f"Chunk {i+1}/{len(chunks)} özetleniyor...")
            result = await self.base.summarize(chunk, language)
            chunk_summaries.append(result.summary)

        # Chunk özetlerini birleştirip meta-özet yap
        combined = "\n\n".join(
            f"[Bölüm {i+1}]: {s}" for i, s in enumerate(chunk_summaries)
        )
        meta_transcript = f"Bu bir uzun toplantının bölümlerinin özetidir:\n\n{combined}"

        logger.info("Meta-özet oluşturuluyor...")
        return await self.base.summarize(meta_transcript, language)

    def _split_transcript(self, transcript: str) -> list[str]:
        words = transcript.split()
        chunk_word_count = self.MAX_CHARS // 6  # Ortalama 6 karakter/kelime
        chunks = []

        for i in range(0, len(words), chunk_word_count):
            chunk = " ".join(words[i: i + chunk_word_count])
            chunks.append(chunk)

        return chunks


# Factory 

def get_llm_service() -> BaseLLMService:
    provider = settings.llm_provider.lower()

    if provider == "anthropic":
        base = AnthropicLLMService()
    else:
        base = OpenAILLMService()

    # Uzun transkripsiyon desteğiyle sar
    return LongTranscriptLLMService(base)