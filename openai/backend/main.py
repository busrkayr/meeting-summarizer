import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from config import settings
from services.storage_service import init_db
from api import api_router

# Logging 

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


#  Lifespan 

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Uygulama başlangıç ve kapanış işlemleri."""
    logger.info("=" * 60)
    logger.info("🎙️  AI Meeting Summarizer başlatılıyor...")
    logger.info(f"    LLM Provider  : {settings.llm_provider.upper()}")
    logger.info(f"    LLM Model     : {settings.llm_model}")
    logger.info(f"    Whisper       : {'LOCAL' if settings.use_local_whisper else 'OpenAI API'}")
    logger.info(f"    Upload Dir    : {settings.upload_dir}")
    logger.info(f"    Database      : {settings.database_url}")
    logger.info(f"    Debug         : {settings.debug}")
    logger.info("=" * 60)

    # Veritabanını hazırla
    await init_db()
    logger.info("✅ Veritabanı hazır")

    # Whisper servisini ön yükle (local modelde gecikmeyi önler)
    if settings.use_local_whisper:
        try:
            from services.whisper_service import get_whisper_singleton
            get_whisper_singleton()
            logger.info("✅ Yerel Whisper modeli yüklendi")
        except Exception as e:
            logger.warning(f"⚠️  Whisper ön yükleme hatası: {e}")

    logger.info("🚀 Uygulama hazır — istekler kabul ediliyor")

    yield

    logger.info("👋 Uygulama kapatılıyor...")


# App

app = FastAPI(
    title="AI Meeting Summarizer",
    description="""
## 🎙️ AI Meeting Summarizer API

Toplantı ses kayıtlarını otomatik olarak metne dönüştürür,
özetler ve aksiyon maddelerini çıkarır.

### Temel Akış
1. `POST /api/transcribe/upload` → Ses yükle (tüm pipeline otomatik çalışır)
2. `GET /api/meetings/{id}` → Sonucu getir
3. `GET /api/summarize/{id}/export` → Markdown olarak dışa aktar

### Alternatif Akış (adım adım)
1. `POST /api/transcribe/upload` → Ses yükle
2. `POST /api/transcribe/{id}/run` → Sadece transkripsiyon
3. `POST /api/summarize/run` → Sadece özetleme
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# Middleware 

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gzip sıkıştırma (transkript metinleri büyük olabilir)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Request Logging Middleware 

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    method = request.method
    path = request.url.path

    response = await call_next(request)

    duration_ms = (time.perf_counter() - start) * 1000
    status_code = response.status_code

    log_fn = logger.warning if status_code >= 400 else logger.info
    log_fn(
        f"{method} {path} → {status_code} "
        f"({duration_ms:.1f}ms)"
    )

    return response


#  Exception Handlers 

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        field = " → ".join(str(loc) for loc in error["loc"])
        errors.append({"field": field, "message": error["msg"]})

    logger.warning(f"Validation hatası [{request.url.path}]: {errors}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": "Geçersiz istek parametreleri",
            "detail": errors,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        f"Beklenmeyen hata [{request.url.path}]: {exc}",
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Sunucu hatası",
            "detail": str(exc) if settings.debug else "Bir hata oluştu",
        },
    )


# Routers 

app.include_router(api_router)


# Health & Root 

@app.get("/", tags=["Health"], summary="Root")
async def root():
    return {
        "name": "AI Meeting Summarizer",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"], summary="Sağlık kontrolü")
async def health_check():
    """Load balancer ve uptime monitor için."""
    checks = {}

    # DB bağlantısı
    try:
        from services.storage_service import engine
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as e:
        checks["database"] = f"error: {e}"

    # OpenAI key varlığı
    checks["openai_key"] = "set" if settings.openai_api_key else "missing"
    checks["anthropic_key"] = "set" if settings.anthropic_api_key else "missing"

    all_ok = all(v == "ok" or v == "set" for v in checks.values())

    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={
            "status": "healthy" if all_ok else "degraded",
            "checks": checks,
            "provider": settings.llm_provider,
            "whisper": "local" if settings.use_local_whisper else "api",
        },
    )


@app.get("/api/supported-formats", tags=["Info"], summary="Desteklenen ses formatları")
async def supported_formats():
    from utils.audio import SUPPORTED_FORMATS
    return {
        "formats": sorted(list(SUPPORTED_FORMATS)),
        "max_size_mb": settings.max_file_size_mb,
        "whisper_model": settings.whisper_model,
    }


# Entry Point 

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info",
        access_log=False,  
    )