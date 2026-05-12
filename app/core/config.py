from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="rag-support-agent-fastapi", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_chat_model: str = Field(default="llama-3.1-70b-versatile", alias="GROQ_CHAT_MODEL")
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1", alias="GROQ_BASE_URL")

    data_dir: Path = Field(default=Path("data"), alias="DATA_DIR")
    upload_dir: Path = Field(default=Path("data/uploads"), alias="UPLOAD_DIR")
    feedback_dir: Path = Field(default=Path("data/feedback"), alias="FEEDBACK_DIR")
    chroma_persist_dir: Path = Field(default=Path("data/chroma"), alias="CHROMA_PERSIST_DIR")
    chroma_collection_name: str = Field(default="business-documents-hash", alias="CHROMA_COLLECTION_NAME")
    chroma_embedding_function: str = Field(default="default", alias="CHROMA_EMBEDDING_FUNCTION")

    chunk_size: int = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, alias="CHUNK_OVERLAP")
    default_top_k: int = Field(default=4, alias="DEFAULT_TOP_K")
    max_upload_mb: int = Field(default=25, alias="MAX_UPLOAD_MB")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        for path in [self.data_dir, self.upload_dir, self.feedback_dir, self.chroma_persist_dir]:
            Path(path).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
