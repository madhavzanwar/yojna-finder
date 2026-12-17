"""Single gateway for all Param 2 Embedding calls + offline stand-in embedder.

HARD RULES:
- Every Param 2 Embedding API call in the entire repo MUST go through this file.
- Every call is logged to logs/model_calls.jsonl (never logging the API key).
- When SUBMISSION_MODE=1, the stand-in embedder is strictly refused.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "logs" / "model_calls.jsonl"
CONFIG_PATH = ROOT / "config.json"

USER_AGENT = "YojanaFinder/1.0 (BharatGen-Embeddathon-2026)"
_LOG_LOCK = threading.Lock()


def _load_dotenv() -> None:
    env_path = ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                val = v.strip().strip("'\"")
                os.environ.setdefault(k.strip(), val)


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "model": "param2-embedding",
        "embedding_dim": 2048,
        "timeout_seconds": 30.0,
        "max_retries": 3,
    }


def is_submission_mode() -> bool:
    """Return True if SUBMISSION_MODE=1 is set."""
    _load_dotenv()
    return os.environ.get("SUBMISSION_MODE", "0").strip() == "1"


def is_standin_active() -> bool:
    """Return True when offline stand-in embedder is configured instead of Param 2."""
    _load_dotenv()
    if is_submission_mode():
        return False
    flag = os.environ.get("USE_STANDIN_EMBEDDER", "0").strip() == "1"
    has_api = bool(os.environ.get("BHARATGEN_API_KEY", "").strip()) and bool(
        os.environ.get("BHARATGEN_API_URL", "").strip()
    )
    return flag or not has_api


def _log_call(
    kind: str,
    num_texts: int,
    total_chars: int,
    latency_s: float,
    status: str,
    cost: float = 0.0,
    backend: str = "param2",
) -> None:
    """Append a single call record to logs/model_calls.jsonl (never logs secrets)."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "kind": kind,
        "backend": backend,
        "num_texts": num_texts,
        "total_chars": total_chars,
        "latency_s": round(latency_s, 4),
        "status": status,
        "cost_inr": cost,
    }
    with _LOG_LOCK:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


def _standin_embed(texts: list[str], dim: int = 2048) -> np.ndarray:
    """Deterministic word/char-trigram hashing stand-in (NOT AI). For offline dev only."""
    if is_submission_mode():
        raise RuntimeError(
            "Stand-in embedder is forbidden when SUBMISSION_MODE=1. "
            "Set BHARATGEN_API_KEY and BHARATGEN_API_URL."
        )
    vecs = np.zeros((len(texts), dim), dtype=np.float32)
    for i, text in enumerate(texts):
        clean = text.lower().strip()
        tokens = clean.split()
        grams = list(tokens)
        for tok in tokens:
            padded = f"#{tok}#"
            for j in range(max(0, len(padded) - 2)):
                grams.append(padded[j : j + 3])
        for g in grams:
            digest = hashlib.blake2b(g.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vecs[i, idx] += sign
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (vecs / norms).astype(np.float32)


def embed_texts(
    texts: list[str],
    kind: Literal["query", "corpus", "eval", "probe", "cache"] = "query",
    instruction: str | None = None,
) -> np.ndarray:
    """Embed a list of texts using Param 2 Embedding (or stand-in if offline dev).

    Returns an L2-normalized float32 numpy array of shape (len(texts), dim).
    """
    if not texts:
        cfg = _load_config()
        return np.zeros((0, int(cfg.get("embedding_dim", 2048))), dtype=np.float32)

    _load_dotenv()
    cfg = _load_config()
    dim = int(cfg.get("embedding_dim", 2048))
    total_chars = sum(len(t) for t in texts)

    if is_standin_active():
        t0 = time.perf_counter()
        vecs = _standin_embed(texts, dim=dim)
        _log_call(kind, len(texts), total_chars, time.perf_counter() - t0, "ok_standin", 0.0, backend="standin")
        return vecs

    api_key = os.environ.get("BHARATGEN_API_KEY", "").strip()
    api_url = os.environ.get("BHARATGEN_API_URL", "").strip()
    if not api_key or not api_url:
        raise RuntimeError(
            "BHARATGEN_API_KEY and BHARATGEN_API_URL must be set in environment or .env"
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
    }
    payload: dict = {
        "model": cfg.get("model", "param2-embedding"),
        "input": texts,
    }
    if instruction:
        payload["instruction"] = instruction

    timeout = float(cfg.get("timeout_seconds", 30.0))
    max_retries = max(1, int(cfg.get("max_retries", 3)))

    last_err: Exception | None = None
    t0 = time.perf_counter()
    with httpx.Client(timeout=timeout) as client:
        for attempt in range(max_retries):
            try:
                resp = client.post(api_url, headers=headers, json=payload)
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        items = sorted(data["data"], key=lambda d: d.get("index", 0))
                        arr = np.array([d["embedding"] for d in items], dtype=np.float32)
                    except (ValueError, KeyError, TypeError) as exc:
                        _log_call(
                            kind,
                            len(texts),
                            total_chars,
                            time.perf_counter() - t0,
                            "err_bad_response",
                            0.0,
                            backend="param2",
                        )
                        raise RuntimeError(f"Malformed Param 2 response: {exc}") from exc

                    norms = np.linalg.norm(arr, axis=1, keepdims=True)
                    norms = np.where(norms == 0, 1.0, norms)
                    arr = (arr / norms).astype(np.float32)
                    _log_call(kind, len(texts), total_chars, time.perf_counter() - t0, "ok", 0.0, backend="param2")
                    return arr

                if resp.status_code in {429, 500, 502, 503, 504} and attempt < max_retries - 1:
                    retry_after = getattr(resp, "headers", {}).get("Retry-After")
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 1.5 * (2**attempt)
                    time.sleep(min(delay, 15.0))
                    continue

                _log_call(
                    kind,
                    len(texts),
                    total_chars,
                    time.perf_counter() - t0,
                    f"http_{resp.status_code}",
                    0.0,
                    backend="param2",
                )
                raise RuntimeError(f"Param 2 API returned HTTP {resp.status_code}: {resp.text[:200]}")
            except httpx.HTTPError as exc:
                last_err = exc
                if attempt < max_retries - 1:
                    time.sleep(1.5 * (2**attempt))
                    continue
                _log_call(
                    kind,
                    len(texts),
                    total_chars,
                    time.perf_counter() - t0,
                    f"err_{type(exc).__name__}",
                    0.0,
                    backend="param2",
                )
                raise RuntimeError(f"Param 2 API request failed: {exc}") from exc

    raise RuntimeError(f"Param 2 API failed after {max_retries} retries: {last_err}")
