from __future__ import annotations

from typing import Any, Dict, List

from langgraph.graph import END, StateGraph

from app.agents.answer_agent import AnswerAgent, WorkerAgent
from app.agents.router_agent import OrchestratorAgent, PlannerAgent, RouterAgent
from app.retrievers.hybrid_retriever import HybridRetriever


class RAGState(dict):
    question: str
    category: str
    context: List[str]
    answer: str


def build_graph(
    retriever: HybridRetriever,
    worker_agent: WorkerAgent | AnswerAgent,
    orchestrator_agent: OrchestratorAgent | PlannerAgent | RouterAgent,
    reranker=None,
    guardrail_agent=None,
    cache=None,
):
    def route_question(state: Dict[str, Any]) -> Dict[str, Any]:
        state["category"] = orchestrator_agent.classify(state["question"])
        return state

    def retrieve_docs(state: Dict[str, Any]) -> Dict[str, Any]:
        docs = retriever.retrieve(state["question"])
        if reranker is not None:
            docs = reranker.rerank(docs, state["question"])
        state["context"] = [doc.page_content for doc in docs]
        return state

    def answer_question(state: Dict[str, Any]) -> Dict[str, Any]:
        context_text = "\n\n---\n\n".join(state["context"])
        answer = worker_agent.answer(state["question"], context_text)
        state["usage"] = getattr(worker_agent, "last_usage", {}) or {}

        if guardrail_agent is not None:
            allowed, safe_answer = guardrail_agent.validate(state["question"], answer, state["context"])
            if not allowed:
                state["answer"] = safe_answer
                return state

        state["answer"] = answer

        if cache is not None:
            cache.set(state["question"].lower(), {"answer": state["answer"], "category": state.get("category")})

        return state

    workflow = StateGraph(dict)
    workflow.add_node("route", route_question)
    workflow.add_node("retrieve", retrieve_docs)
    workflow.add_node("answer", answer_question)

    workflow.set_entry_point("route")
    workflow.add_edge("route", "retrieve")
    workflow.add_edge("retrieve", "answer")
    workflow.add_edge("answer", END)

    return workflow.compile()


def run_query(graph, question: str) -> Dict[str, Any]:
    return graph.invoke({"question": question})
