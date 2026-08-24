from __future__ import annotations

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.llm.openai_client import get_llm
from app.prompts.templates import router_prompt_template


class OrchestratorAgent:
    def __init__(self, llm=None):
        self.llm = llm or get_llm()
        self.chain = (
            PromptTemplate.from_template(router_prompt_template)
            | self.llm
            | StrOutputParser()
        )

    def classify(self, question: str) -> str:
        result = self.chain.invoke({"question": question}).strip().lower()
        return result if result else "unknown"


class PlannerAgent(OrchestratorAgent):
    """Planning agent that decides the category and intent before retrieval."""

    pass


RouterAgent = OrchestratorAgent

__all__ = ["OrchestratorAgent", "PlannerAgent", "RouterAgent"]
