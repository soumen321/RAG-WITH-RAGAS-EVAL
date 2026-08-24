import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.api.main import create_app
from app.config.settings import Settings
from app.graph.rag_graph import build_graph
from app.retrievers.hybrid_retriever import HybridRetriever


class FakeRetriever:
    def retrieve(self, question):
        return [SimpleNamespace(page_content=f"context for: {question}")]


class FakeWorker:
    def answer(self, question, context):
        return f"Answer for: {question}"


class FakeOrchestrator:
    def classify(self, question):
        return "faq"


class StartupValidationTests(unittest.TestCase):
    def test_missing_openai_api_key_raises_error(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings(openai_api_key="")
            with self.assertRaises(ValueError):
                Settings.validate_required_settings(settings)

    def test_valid_settings_loads_api_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            settings = Settings()
            self.assertEqual(settings.openai_api_key, "test-key")
            Settings.validate_required_settings(settings)

    def test_create_app_handles_failed_vector_store_init(self):
        with patch("app.api.main.load_documents_from_markdown", return_value=[]), patch(
            "app.api.main.build_vector_store", side_effect=Exception("invalid api key")
        ):
            app = create_app()
            self.assertFalse(getattr(app.state, "rag_ready", True))

    def test_create_app_starts_for_auth_even_without_openai_key(self):
        with patch("app.api.main.Settings") as mock_settings:
            mock_settings.return_value.openai_api_key = ""
            app = create_app()
            self.assertFalse(getattr(app.state, "rag_ready", True))

    def test_graph_keeps_question_state_for_retrieval(self):
        graph = build_graph(FakeRetriever(), FakeWorker(), FakeOrchestrator())
        result = graph.invoke({"question": "test question"})
        self.assertEqual(result["question"], "test question")
        self.assertIn("context", result)
        self.assertIn("answer", result)

    def test_hybrid_retriever_prioritizes_keyword_signal_over_vector_order(self):
        class FakeVectorStore:
            def __init__(self, docs):
                self.docs = docs

            def similarity_search(self, query, k=5):
                return self.docs[:k]

        docs = [
            SimpleNamespace(page_content="Azure platform outage impacts cloud connectivity and customer support."),
            SimpleNamespace(page_content="Warehouse operations team handles outage incidents during peak shipping hours."),
            SimpleNamespace(page_content="Shipping delays are usually resolved by the inventory team."),
        ]

        retriever = HybridRetriever(FakeVectorStore(docs), k=2, keyword_k=2)
        result = retriever.retrieve("warehouse outage")

        self.assertEqual(result[0].page_content, docs[1].page_content)
        self.assertEqual(len(result), 2)


if __name__ == "__main__":
    unittest.main()
