from __future__ import annotations

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.config.settings import settings


def get_llm(**kwargs):
    return ChatOpenAI(
        model=settings.openai_model,
        temperature=0.2,
        api_key=settings.openai_api_key,
        **kwargs,
    )


def get_embedding_model(**kwargs):
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
        **kwargs,
    )
