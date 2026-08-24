from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "rag-with-ragas-openai-chromadb"
    log_level: str = "INFO"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    chroma_persist_directory: str = "./.chroma"
    chroma_collection_name: str = "rag_knowledge"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def validate_required_settings(cls, instance: "Settings | None" = None):
        active = instance or cls()
        if not active.openai_api_key:
            raise ValueError(
                "Missing OPENAI_API_KEY. Please create a .env file from .env.example and add your API key."
            )


settings = Settings()
