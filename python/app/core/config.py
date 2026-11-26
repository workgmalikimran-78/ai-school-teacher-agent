import sys
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    service_name: str = "ai-school-teacher-ai-engine"

    llm_provider: str = "anthropic"
    llm_model: str = "claude-sonnet-5"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 1024
    llm_fallback_provider: str | None = None
    llm_fallback_model: str | None = None

    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"

    chroma_host: str | None = None
    chroma_port: int = 8001
    chroma_collection_name: str = "curriculum_documents"
    chroma_persist_directory: str = "./chroma_data"

    chunk_size: int = 1000
    chunk_overlap: int = 150
    rag_top_k: int = 4

    document_storage_directory: str = "./uploaded_documents"

    checkpoint_db_path: str = "./checkpoints.db"
    quiz_default_question_count: int = 5
    mcp_python_executable: str = sys.executable

    rate_limit_max_requests: int = 20
    rate_limit_window_seconds: float = 60.0

    java_backend_base_url: str = "http://localhost:8080"
    internal_api_key: str = "dev-only-insecure-internal-key-change-me"
    audit_enabled: bool = True

    otel_exporter_otlp_endpoint: str = "localhost:4317"


@lru_cache
def get_settings() -> Settings:
    return Settings()
