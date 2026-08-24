from __future__ import annotations

from typing import Any, List

from langchain_core.documents import Document
from langchain_chroma import Chroma
from rank_bm25 import BM25Okapi


class HybridRetriever:
    def __init__(self, vector_store: Chroma, k: int = 5, keyword_k: int = 5):
        self.vector_store = vector_store
        self.k = k
        self.keyword_k = keyword_k

    @staticmethod
    def _doc_key(doc: Document) -> str:
        metadata = getattr(doc, "metadata", {}) or {}
        if metadata:
            for key in ("id", "doc_id", "source", "uri"):
                value = metadata.get(key)
                if value:
                    return str(value)
        return doc.page_content

    def _keyword_search(self, query: str, docs: List[Document]) -> List[Document]:
        if not docs:
            return []

        tokenized_query = [token for token in query.lower().split() if token]
        if not tokenized_query:
            return docs[: self.keyword_k]

        tokenized_docs = [doc.page_content.lower().split() for doc in docs]
        bm25 = BM25Okapi(tokenized_docs)
        scores = bm25.get_scores(tokenized_query)
        ranked = sorted(
            zip(docs, scores),
            key=lambda x: x[1],
            reverse=True,
        )
        return [doc for doc, _ in ranked[: self.keyword_k]]

    def retrieve(self, query: str) -> List[Document]:
        vector_docs = self.vector_store.similarity_search(query, k=max(self.k, self.keyword_k))
        if not vector_docs:
            return []

        keyword_docs = self._keyword_search(query, vector_docs)
        score_map: dict[str, dict[str, Any]] = {}
        tokenized_query = [token for token in query.lower().split() if token]

        for rank, doc in enumerate(vector_docs):
            key = self._doc_key(doc)
            score_map.setdefault(key, {"doc": doc, "score": 0.0})
            score_map[key]["score"] += max(0.0, float(len(vector_docs) - rank)) * 0.25

        if tokenized_query:
            tokenized_docs = [doc.page_content.lower().split() for doc in vector_docs]
            bm25 = BM25Okapi(tokenized_docs)
            bm25_scores = bm25.get_scores(tokenized_query)
            for doc, score in zip(vector_docs, bm25_scores):
                key = self._doc_key(doc)
                score_map.setdefault(key, {"doc": doc, "score": 0.0})
                score_map[key]["score"] += max(0.0, float(score)) * 10.0

                doc_tokens = set(doc.page_content.lower().split())
                overlap = len(set(tokenized_query).intersection(doc_tokens))
                score_map[key]["score"] += overlap * 25.0

        for doc in keyword_docs:
            key = self._doc_key(doc)
            score_map.setdefault(key, {"doc": doc, "score": 0.0})
            score_map[key]["score"] += 5.0

        ranked = sorted(score_map.values(), key=lambda item: item["score"], reverse=True)
        return [item["doc"] for item in ranked[: self.k]]
