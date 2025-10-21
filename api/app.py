from __future__ import annotations

import asyncio
from typing import Any, Dict

from fastapi import Body, Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage
from prometheus_client import Counter, Gauge, generate_latest

from api.auth import get_user
from core.config import get_settings
from core.logging import configure_logging, get_logger
from rag.pipeline import get_pipeline

configure_logging()
log = get_logger(__name__)
settings = get_settings()
app = FastAPI(title="Engineering Brain API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REQUEST_COUNTER = Counter("eng_brain_requests_total", "Total ask requests", ["tenant"])
LATENCY_GAUGE = Gauge("eng_brain_last_latency_seconds", "Latency of last ask request", ["tenant"])


@app.get("/healthz")
async def healthcheck() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
async def metrics() -> Response:
    if not settings.enable_prometheus:
        raise HTTPException(status_code=404, detail="Prometheus disabled")
    return Response(generate_latest(), media_type="text/plain; version=0.0.4")


@app.post("/ask")
async def ask(payload: Dict[str, Any] = Body(...), user: Dict[str, Any] = Depends(get_user)) -> Dict[str, Any]:
    question = (payload.get("question") or "").strip()
    history = payload.get("history") or []
    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    log.info("api.ask", user=user["sub"], tenant=user["tenant_id"])
    pipeline = get_pipeline()

    loop = asyncio.get_event_loop()

    def _invoke() -> AIMessage:
        return pipeline.invoke(question, groups=user["groups"], tenant_id=user["tenant_id"], history=history)

    start = loop.time()
    response: AIMessage = await loop.run_in_executor(None, _invoke)
    duration = loop.time() - start

    REQUEST_COUNTER.labels(user["tenant_id"]).inc()
    LATENCY_GAUGE.labels(user["tenant_id"]).set(duration)

    return {"answer": response.content}
