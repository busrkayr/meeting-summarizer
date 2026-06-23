┌─────────────────────────────────────────────┐
│                  Frontend                    
│          React + Vite (port 5173)           │
└──────────────────┬──────────────────────────┘
                   │ HTTP / FormData
┌──────────────────▼──────────────────────────┐
│               FastAPI Backend                
│                 (port 8000)                  
│                                              
│  ┌─────────────┐   ┌────────────────────┐   │
│  │   Whisper   │   │    LLM Service     │   │
│  │  Service    │   │  OpenAI/Anthropic  │   │
│  │  (STT)      │   │  Özet + Aksiyon    │   │
│  └──────┬──────┘   └─────────┬──────────┘   │
│         │                    │              │
│  ┌──────▼────────────────────▼──────────┐   │
│  │         Meeting Service              │   │
│  │    (Pipeline Orchestration)          │   │
│  └──────────────────┬───────────────────┘   │
│                     │                       │
│  ┌──────────────────▼───────────────────┐   │
│  │         Storage Service              │   │
│  │      SQLite (aiosqlite)              │   │
│  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

---

##  Desteklenen Ses Formatları

`mp3` · `mp4` · `wav` · `m4a` · `webm` · `ogg` · `flac` · `mpeg` · `mpga`

---

##  Geliştirme Yol Haritası

- [ ] WebSocket ile gerçek zamanlı durum güncellemesi
- [ ] Zoom / Google Meet bot entegrasyonu
- [ ] Konuşmacı ayrıştırma (diarization)
- [ ] Çoklu dil desteği (otomatik algılama)
- [ ] Slack / Notion export
- [ ] Kullanıcı kimlik doğrulama