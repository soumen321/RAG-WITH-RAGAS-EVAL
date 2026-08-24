from __future__ import annotations

from typing import Iterable

from langchain_core.documents import Document


class RerankerService:
    def __init__(self):
        self.name = "simple_keyword_reranker"

    def rerank(self, documents: Iterable[Document], query: str) -> list[Document]:
        ranked: list[tuple[int, Document]] = []
        normalized_query = query.lower().split()

        for doc in documents:
            content = doc.page_content.lower()
            score = sum(1 for term in normalized_query if term in content)
            ranked.append((score, doc))

        ranked.sort(key=lambda item: item[0], reverse=True)
        return [doc for _, doc in ranked]
