from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os


class Settings(BaseSettings):
    # Ollama (yerel LLM)
    ollama_host: str = Field(default="http://localhost:11434", env="OLLAMA_HOST")
    ollama_model: str = Field(default="gemma2:2b", env="OLLAMA_MODEL")

    # Whisper (yerel STT — varsayılan artık her zaman local)
    whisper_local_model: str = Field(default="base", env="WHISPER_LOCAL_MODEL")
    use_local_whisper: bool = Field(default=True, env="USE_LOCAL_WHISPER")

    # LLM
    summary_language: str = Field(default="tr", env="SUMMARY_LANGUAGE")

    # Server
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    debug: bool = Field(default=True, env="DEBUG")

    # Storage
    database_url: str = Field(
        default="sqlite+aiosqlite:///./meetings.db", env="DATABASE_URL"
    )
    upload_dir: str = Field(default="./uploads", env="UPLOAD_DIR")
    max_file_size_mb: int = Field(default=200, env="MAX_FILE_SIZE_MB")

    # CORS
    allowed_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"],
        env="ALLOWED_ORIGINS",
    )

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    def ensure_upload_dir(self):
        os.makedirs(self.upload_dir, exist_ok=True)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()
settings.ensure_upload_dir()