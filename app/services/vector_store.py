from __future__ import annotations

from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.config.settings import settings
from app.llm.openai_client import get_embedding_model


def build_vector_store(documents: list[Document], persist_directory: str | None = None) -> Chroma:
    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=get_embedding_model(),
        collection_name=settings.chroma_collection_name,
        persist_directory=persist_directory or settings.chroma_persist_directory,
    )
    return vector_store


def load_vector_store(persist_directory: str | None = None) -> Chroma:
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=get_embedding_model(),
        persist_directory=persist_directory or settings.chroma_persist_directory,
    )
