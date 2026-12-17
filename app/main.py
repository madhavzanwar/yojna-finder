"""FastAPI backend for Yojana Finder."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.search import SchemeSearchEngine, UserFacts

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="Yojana Finder", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_engine: SchemeSearchEngine | None = None
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def get_engine() -> SchemeSearchEngine:
    global _engine
    if _engine is None:
        _engine = SchemeSearchEngine()
    return _engine


class SearchRequest(BaseModel):
    query: str = Field(..., max_length=1000)
    lang: str = Field(default="en", max_length=10)
    state: str | None = Field(default=None, max_length=80)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, max_length=20)
    category: str | None = Field(default=None, max_length=20)
    income: int | None = Field(default=None, ge=0, le=100_000_000)
    occupation: str | None = Field(default=None, max_length=40)


def _check_rate_limit(client_ip: str, limit_per_min: int) -> None:
    now = time.monotonic()
    q = _rate_buckets[client_ip]
    while q and now - q[0] > 60.0:
        q.popleft()
    if len(q) >= limit_per_min:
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
    limit = int(engine.config.get("rate_limit_per_minute", 60))
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip, limit)

    facts = UserFacts(
        state=req.state,
        age=req.age,
        gender=req.gender,
        category=req.category,
        income=req.income,
        occupation=req.occupation,
    )
    return engine.search(req.query, facts=facts)
