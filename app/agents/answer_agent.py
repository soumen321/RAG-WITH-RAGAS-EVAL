from __future__ import annotations

from langchain_core.prompts import PromptTemplate

from app.llm.openai_client import get_llm
from app.prompts.templates import answer_prompt_template


class WorkerAgent:
    def __init__(self, llm=None):
        self.llm = llm or get_llm()
        self.prompt = PromptTemplate.from_template(answer_prompt_template)
        self.last_usage = {}

    def answer(self, question: str, context: str) -> str:
        prompt = self.prompt.format(question=question, context=context)
        response = self.llm.invoke(prompt)
        self.last_usage = getattr(response, "response_metadata", {}).get("token_usage", {}) or {}
        return response.content if hasattr(response, "content") else str(response)


class AnswerAgent(WorkerAgent):
    """Default worker/answer agent used by the RAG graph."""

    pass


__all__ = ["WorkerAgent", "AnswerAgent"]
