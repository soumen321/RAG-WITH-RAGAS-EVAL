from __future__ import annotations

import asyncio
import json

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agents.answer_agent import AnswerAgent
from app.agents.guardrail_agent import GuardrailAgent
from app.agents.router_agent import OrchestratorAgent
from app.api.auth import router as auth_router, rbac_service
from app.config.settings import Settings
from app.graph.rag_graph import build_graph
from app.retrievers.hybrid_retriever import HybridRetriever
from app.services.cache_service import CacheService
from app.services.document_loader import load_documents_from_markdown
from app.services.observability import add_observability_middleware, get_logger, get_trace_id
from app.services.reranker import RerankerService
from app.services.vector_store import build_vector_store

ROLE_PERMISSIONS = {
    "employee": {"read"},
    "manager": {"read", "answer"},
    "admin": {"read", "answer", "admin"},
}

logger = get_logger(__name__)


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    category: str | None = None
    trace_id: str
    usage: dict | None = None


def resolve_session(authorization: str | None) -> dict | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None

    token = authorization.split(" ", 1)[1].strip()
    return rbac_service.validate_session(token)


def resolve_role(authorization: str | None, x_user_role: str | None) -> str:
    session = resolve_session(authorization)
    if session:
        role = session["role"].lower()
        if role in ROLE_PERMISSIONS:
            return role

    role = (x_user_role or "employee").lower()
    if role in ROLE_PERMISSIONS:
        return role

    raise HTTPException(status_code=403, detail="Access denied for this role.")


def create_app() -> FastAPI:
    settings = Settings()

    app = FastAPI(title="RAG API")
    add_observability_middleware(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth_router)

    retriever = None
    vector_store = None

    if not settings.openai_api_key:
        logger.warning(
            "OpenAI API key is not configured yet; auth endpoints remain available but RAG query generation is disabled until setup is complete."
        )
    else:
        try:
            documents = load_documents_from_markdown("data/sample_documents/knowledge_base.md")
            vector_store = build_vector_store(documents)
            retriever = HybridRetriever(vector_store=vector_store, k=5, keyword_k=5)
        except Exception as exc:
            logger.exception("RAG startup failed: %s", exc)
            retriever = None
            vector_store = None

    reranker = RerankerService()
    cache = CacheService()
    graph = None
    guardrail_agent = None

    if retriever is not None:
        try:
            guardrail_agent = GuardrailAgent()
            orchestrator_agent = OrchestratorAgent()
            worker_agent = AnswerAgent()
            graph = build_graph(
                retriever,
                worker_agent,
                orchestrator_agent,
                reranker=reranker,
                guardrail_agent=guardrail_agent,
                cache=cache,
            )
        except Exception as exc:
            logger.exception("RAG graph initialization failed: %s", exc)
            graph = None
            guardrail_agent = None

    app.state.rag_ready = graph is not None

    @app.get("/health")
    def health():
        logger.info("Health check requested")
        return {"status": "ok", "rag_ready": app.state.rag_ready}

    @app.post("/query", response_model=QueryResponse)
    def query(
        payload: QueryRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_user_role: str | None = Header(default=None, alias="x-user-role"),
    ):
        if not app.state.rag_ready:
            raise HTTPException(
                status_code=503,
                detail="RAG service is unavailable because the OpenAI credentials or vector store setup failed.",
            )

        role = resolve_role(authorization, x_user_role)
        if role not in ROLE_PERMISSIONS or "read" not in ROLE_PERMISSIONS[role]:
            raise HTTPException(status_code=403, detail="Access denied for this role.")

        question = payload.question.strip()
        trace_id = get_trace_id()
        logger.info("Incoming query | role=%s | trace_id=%s | question=%s", role, trace_id, question)

        cached = cache.get(question.lower())
        if cached:
            logger.info("Cache hit | trace_id=%s", trace_id)
            return QueryResponse(answer=cached["answer"], category=cached["category"], trace_id=trace_id, usage=None)

        result = graph.invoke({"question": question})
        answer = result.get("answer", "")
        category = result.get("category")
        usage = result.get("usage") or {}

        allowed, safe_answer = guardrail_agent.validate(question, answer, result.get("context"))
        if not allowed:
            logger.warning("Guardrail rejected response | trace_id=%s | reason=%s", trace_id, safe_answer)
            session = resolve_session(authorization)
            if session:
                rbac_service.save_chat_turn(session["username"], session["role"], question, safe_answer)
            return QueryResponse(answer=safe_answer, category=category, trace_id=trace_id, usage=usage)

        cache.set(question.lower(), {"answer": safe_answer, "category": category})
        session = resolve_session(authorization)
        if session:
            rbac_service.save_chat_turn(session["username"], session["role"], question, safe_answer)
        logger.info("Query processed successfully | trace_id=%s", trace_id)
        return QueryResponse(answer=safe_answer, category=category, trace_id=trace_id, usage=usage)

    @app.post("/query/stream")
    async def query_stream(
        payload: QueryRequest,
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_user_role: str | None = Header(default=None, alias="x-user-role"),
    ):
        if not app.state.rag_ready:
            raise HTTPException(
                status_code=503,
                detail="RAG service is unavailable because the OpenAI credentials or vector store setup failed.",
            )

        role = resolve_role(authorization, x_user_role)
        if role not in ROLE_PERMISSIONS or "read" not in ROLE_PERMISSIONS[role]:
            raise HTTPException(status_code=403, detail="Access denied for this role.")

        question = payload.question.strip()
        trace_id = get_trace_id()
        logger.info("Incoming stream query | role=%s | trace_id=%s | question=%s", role, trace_id, question)

        async def event_stream():
            try:
                yield "data: %s\n\n" % json.dumps({"type": "status", "text": "Thinking..."})
                await asyncio.sleep(0.25)
                yield "data: %s\n\n" % json.dumps({"type": "status", "text": "Retrieving documents..."})
                await asyncio.sleep(0.25)
                cached = cache.get(question.lower())
                if cached:
                    answer = cached["answer"]
                    usage = {}
                    category = cached.get("category")
                else:
                    result = graph.invoke({"question": question})
                    answer = result.get("answer", "")
                    usage = result.get("usage") or {}
                    category = result.get("category")
                    allowed, safe_answer = guardrail_agent.validate(question, answer, result.get("context"))
                    if not allowed:
                        answer = safe_answer
                    cache.set(question.lower(), {"answer": answer, "category": category})

                session = resolve_session(authorization)
                if session:
                    rbac_service.save_chat_turn(session["username"], session["role"], question, answer)

                yield "data: %s\n\n" % json.dumps({"type": "status", "text": "Ranking context..."})
                await asyncio.sleep(0.25)
                yield "data: %s\n\n" % json.dumps({"type": "status", "text": "Generating answer..."})
                await asyncio.sleep(0.15)

                for char in answer:
                    yield "data: %s\n\n" % json.dumps({"type": "answer", "text": char})
                    await asyncio.sleep(0.02)

                yield "data: %s\n\n" % json.dumps({"type": "usage", "usage": usage})
            except Exception as exc:
                logger.exception("Stream query failed | trace_id=%s", trace_id)
                yield "data: %s\n\n" % json.dumps({"type": "error", "text": str(exc)})

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    return app


app = create_app()
