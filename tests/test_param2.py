"""Unit tests for app/param2.py (single gateway, logging, no key leak, submission guard)."""
from __future__ import annotations

import json
import httpx
import numpy as np
import pytest

from app import param2


def test_standin_refused_in_submission_mode(monkeypatch):
    monkeypatch.setenv("SUBMISSION_MODE", "1")
    monkeypatch.delenv("BHARATGEN_API_KEY", raising=False)
    monkeypatch.delenv("BHARATGEN_API_URL", raising=False)
    with pytest.raises(RuntimeError, match="SUBMISSION_MODE=1"):
        param2._standin_embed(["hello"])
    with pytest.raises(RuntimeError):
        param2.embed_texts(["hello"], kind="query")


def test_standin_works_offline_and_logs_without_key(monkeypatch, tmp_path):
    log_file = tmp_path / "model_calls.jsonl"
    monkeypatch.setattr(param2, "LOG_PATH", log_file)
    monkeypatch.setenv("SUBMISSION_MODE", "0")
    monkeypatch.setenv("USE_STANDIN_EMBEDDER", "1")
    monkeypatch.setenv("BHARATGEN_API_KEY", "sk-secret-do-not-log")

    vecs = param2.embed_texts(["widow farmer in Bihar", "किसान पेंशन"], kind="query")
    assert vecs.shape == (2, 2048)
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-4)

    logged = log_file.read_text(encoding="utf-8")
    assert "sk-secret-do-not-log" not in logged
    rec = json.loads(logged.strip().splitlines()[-1])
    assert rec["kind"] == "query"
    assert rec["num_texts"] == 2
    assert rec["backend"] == "standin"


def test_param2_api_request_format_and_retry(monkeypatch, tmp_path):
    log_file = tmp_path / "model_calls.jsonl"
    monkeypatch.setattr(param2, "LOG_PATH", log_file)
    monkeypatch.setenv("SUBMISSION_MODE", "1")
    monkeypatch.setenv("USE_STANDIN_EMBEDDER", "0")
    monkeypatch.setenv("BHARATGEN_API_KEY", "sk-test-key-xyz")
    monkeypatch.setenv("BHARATGEN_API_URL", "https://example.invalid/v1/embeddings")

    calls = []

    class FakeResp:
        def __init__(self, status_code, body):
            self.status_code = status_code
            self._body = body
            self.text = json.dumps(body)

        def json(self):
            return self._body

    class FakeClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, headers=None, json=None):
            calls.append((url, headers, json))
            if len(calls) == 1:
                return FakeResp(503, {"error": "busy"})
            vec = [0.0] * 2048
            vec[0] = 3.0
            vec[1] = 4.0
            return FakeResp(200, {"model": "param2-embedding", "data": [{"index": 0, "embedding": vec}]})

    monkeypatch.setattr(httpx, "Client", FakeClient)
    monkeypatch.setattr(param2.time, "sleep", lambda _: None)

    out = param2.embed_texts(["hello"], kind="probe")
    assert len(calls) == 2
    url, headers, payload = calls[1]
    assert url == "https://example.invalid/v1/embeddings"
    assert headers["User-Agent"] == param2.USER_AGENT
    assert payload["model"] == "param2-embedding"
    assert payload["input"] == ["hello"]
    assert np.isclose(np.linalg.norm(out[0]), 1.0)

    logged = log_file.read_text(encoding="utf-8")
    assert "sk-test-key-xyz" not in logged
    assert '"status": "ok"' in logged
