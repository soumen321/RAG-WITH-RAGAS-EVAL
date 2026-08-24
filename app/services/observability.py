from __future__ import annotations

import logging
import uuid
from contextvars import ContextVar

from fastapi import FastAPI, Request

TRACE_ID_CONTEXT: ContextVar[str | None] = ContextVar("trace_id", default=None)


def get_trace_id() -> str:
    trace_id = TRACE_ID_CONTEXT.get()
    return trace_id or "unknown"


def add_observability_middleware(app: FastAPI):
    @app.middleware("http")
    async def trace_request(request: Request, call_next):
        trace_id = request.headers.get("x-trace-id") or str(uuid.uuid4())
        token = TRACE_ID_CONTEXT.set(trace_id)
        try:
            response = await call_next(request)
            response.headers["x-trace-id"] = trace_id
            return response
        finally:
            TRACE_ID_CONTEXT.reset(token)

    return app


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | trace_id=%(trace_id)s | %(message)s"))
        logger.addHandler(handler)

    logger.filters.clear()
    logger.addFilter(lambda record: setattr(record, "trace_id", getattr(record, "trace_id", get_trace_id())) or True)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
