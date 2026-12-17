"""FastAPI backend for Yojana Finder."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.search import SchemeSearchEngine, UserFacts

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Yojana Finder", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_engine: SchemeSearchEngine | None = None
_engine_lock = threading.Lock()
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()


def get_engine() -> SchemeSearchEngine:
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = SchemeSearchEngine()
    return _engine


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.exception_handler(RuntimeError)
async def runtime_error_handler(request: Request, exc: RuntimeError):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


class SearchRequest(BaseModel):
    query: str = Field(..., max_length=1000)
    lang: Literal["en", "hi", "mr", "ta", "bn", "gu"] = "en"
    state: str | None = Field(default=None, max_length=80)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: Literal["female", "male", ""] | None = None
    category: Literal["SC", "ST", "OBC", "General", ""] | None = None
    income: int | None = Field(default=None, ge=0, le=100_000_000)
    occupation: str | None = Field(default=None, max_length=40)


def _check_rate_limit(client_ip: str, limit_per_min: int) -> None:
    limit = max(1, limit_per_min)
    now = time.monotonic()
    with _rate_lock:
        # Prune stale keys periodically to bound memory
        if len(_rate_buckets) > 1000:
            stale = [ip for ip, dq in _rate_buckets.items() if not dq or now - dq[-1] > 60.0]
            for ip in stale:
                del _rate_buckets[ip]
        q = _rate_buckets[client_ip]
        while q and now - q[0] > 60.0:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(
                status_code=429,
                detail="Too many searches. Please wait a moment and try again.",
            )
        q.append(now)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
def api_status() -> dict[str, Any]:
    return get_engine().status()


@app.get("/api/states")
def api_states() -> dict[str, list[str]]:
    engine = get_engine()
    states = sorted(
        {
            s["state"]
            for s in engine.schemes
            if s.get("state") and s["state"] not in {"Central", "unknown"}
        }
    )
    return {"states": states}


@app.post("/api/search")
def api_search(req: SearchRequest, request: Request) -> dict[str, Any]:
    engine = get_engine()
    if not req.query.strip():
        return engine.search("")

    limit = int(engine.config.get("rate_limit_per_minute", 60))
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip, limit)

    facts = UserFacts(
        state=req.state,
        age=req.age,
        gender=req.gender or None,
        category=req.category or None,
        income=req.income,
        occupation=req.occupation,
    )
    return engine.search(req.query, facts=facts)
