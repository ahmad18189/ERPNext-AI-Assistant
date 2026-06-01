from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ERPNext AI Assistant"
    debug: bool = True
    api_host: str = "127.0.0.1"
    api_port: int = 8765

    # SQLite default; set DATABASE_URL for PostgreSQL
    database_url: str = "sqlite:///./data/erp_ai.db"

    # Encryption key for stored API secrets (generate for production)
    secret_key: str = "change-me-in-production-use-32-byte-key!!"

    # Qdrant
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_collection: str = "erp_knowledge"
    embedding_model: str = "all-MiniLM-L6-v2"

    # AI defaults
    default_ai_provider: str = "ollama"
    default_ai_model: str = "llama3.1:8b"
    default_temperature: float = 0.7
    default_max_tokens: int = 4096

    # Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"

    # OpenAI / OpenRouter
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"

    @property
    def data_dir(self) -> Path:
        p = Path(__file__).resolve().parent.parent / "data"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def sqlite_path(self) -> Path:
        if self.database_url.startswith("sqlite"):
            return self.data_dir / "erp_ai.db"
        return self.data_dir / "erp_ai.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
