from __future__ import annotations

from pathlib import Path

from app.agents.answer_agent import AnswerAgent
from app.agents.router_agent import OrchestratorAgent
from app.config.settings import Settings
from app.graph.rag_graph import build_graph
from app.retrievers.hybrid_retriever import HybridRetriever
from app.services.document_loader import load_documents_from_markdown
from app.services.vector_store import build_vector_store
from app.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    settings = Settings()
    Settings.validate_required_settings(settings)

    docs_path = Path("data/sample_documents/knowledge_base.md")
    documents = load_documents_from_markdown(docs_path)
    vector_store = build_vector_store(documents)
    retriever = HybridRetriever(vector_store=vector_store, k=5, keyword_k=5)
    orchestrator_agent = OrchestratorAgent()
    worker_agent = AnswerAgent()
    graph = build_graph(retriever, worker_agent, orchestrator_agent)

    sample_questions = [
        "What is the remote work policy?",
        "How do I reset my password?",
        "What are the security guidelines for data sharing?",
        "What should I do after a critical incident?",
        "How long do customer records need to be retained?",
    ]

    for question in sample_questions:
        result = graph.invoke({"question": question})
        logger.info("Question: %s", question)
        logger.info("Answer: %s", result.get("answer"))


if __name__ == "__main__":
    main()
