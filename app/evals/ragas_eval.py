from __future__ import annotations

import os
from pathlib import Path

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision

from app.config.settings import settings
from app.evals.sample_queries import SAMPLE_QUERIES
from app.services.document_loader import load_documents_from_markdown
from app.services.vector_store import build_vector_store
from app.agents.answer_agent import AnswerAgent
from app.agents.router_agent import OrchestratorAgent
from app.retrievers.hybrid_retriever import HybridRetriever
from app.graph.rag_graph import build_graph
from app.llm.openai_client import get_embedding_model, get_llm


def _build_reference(question: str) -> str:
    q = question.lower()
    if "remote work" in q:
        return "The company supports remote work for up to three days per week, subject to manager approval and team needs."
    if "password" in q or "reset" in q:
        return "Employees should contact the IT service desk through the support portal and verify their identity using MFA."
    if "security" in q or "sensitive" in q or "encryption" in q:
        return "Sensitive data should never be shared in public channels or email attachments and must be protected with encryption at rest and in transit."
    if "incident" in q:
        return "Critical incidents must be escalated to the incident commander within 15 minutes and tracked in the incident management system."
    if "expense" in q or "travel" in q:
        return "Travel expenses must be submitted within 30 days of the trip end date, with receipts attached and manager approval."
    if "onboard" in q or "training" in q:
        return "New employees must complete security training within 30 days of their start date, and HR coordinates the employee enrollment process."
    if "access" in q or "production" in q:
        return "Access to production systems requires least-privilege permissions and quarterly review of entitlements."
    if "vendor" in q or "risk" in q:
        return "All vendors must complete risk review before procurement and sign the approved data processing agreement before access is granted."
    if "retention" in q or "records" in q:
        return "Customer records are retained for seven years unless a legal hold or regulatory requirement says otherwise."
    if "support" in q or "ticket" in q:
        return "Support cases are triaged first by issue severity, then by product area, and customer communication is expected within one business day."
    return "Relevant internal policy information from the company knowledge base."


def run_eval():
    if not settings.openai_api_key:
        raise ValueError("Missing OPENAI_API_KEY. Add it to the project .env before running RAGAS evaluation.")

    os.environ["OPENAI_API_KEY"] = settings.openai_api_key
    os.environ.setdefault("OPENAI_MODEL", settings.openai_model)

    docs_path = Path("data/sample_documents/knowledge_base.md")
    documents = load_documents_from_markdown(docs_path)
    vector_store = build_vector_store(documents)
    retriever = HybridRetriever(vector_store=vector_store, k=5, keyword_k=5)

    worker_agent = AnswerAgent()
    orchestrator_agent = OrchestratorAgent()
    graph = build_graph(retriever, worker_agent, orchestrator_agent)

    questions = SAMPLE_QUERIES
    answers = []
    contexts = []
    references = []

    for question in questions:
        result = graph.invoke({"question": question})
        answers.append(result.get("answer", ""))
        contexts.append(result.get("context", []))
        references.append(_build_reference(question))

    dataset = Dataset.from_dict({
        "user_input": questions,
        "response": answers,
        "retrieved_contexts": contexts,
        "reference": references,
    })

    llm = get_llm()
    embeddings = get_embedding_model()

    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision],
        llm=llm,
        embeddings=embeddings,
    )

    print(result)
    return result


if __name__ == "__main__":
    run_eval()
