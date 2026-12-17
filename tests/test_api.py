"""API endpoint tests using FastAPI TestClient."""
from __future__ import annotations

import json
import numpy as np
from fastapi.testclient import TestClient

from app import main
from app.search import SchemeSearchEngine


def test_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("SUBMISSION_MODE", "0")
    schemes = [
        {
            "id": "pm-kisan",
            "name": "PM Kisan",
            "state": "Central",
            "ministry": "Agriculture",
            "tags": "farmer",
            "description": "Farmer income support",
            "benefits": "Rs 6000 per year",
            "benefit_one_liner": "Rs 6000 per year.",
            "eligibility_text": "Small and marginal farmers",
            "documents": ["Aadhaar"],
            "official_url": "https://pmkisan.gov.in",
            "apply_url": "https://pmkisan.gov.in",
            "min_age": "unknown",
            "max_age": "unknown",
            "gender": "all",
            "category": "unknown",
            "income_limit": "unknown",
            "occupation": "farmer",
        }
    ]
    sp = tmp_path / "schemes.jsonl"
    sp.write_text(json.dumps(schemes[0]), encoding="utf-8")
    vecs = np.zeros((1, 2048), dtype=np.float16)
    vecs[0, 0] = 1.0
    np.save(tmp_path / "vectors_000.npy", vecs)
    (tmp_path / "vectors_meta.json").write_text(
        json.dumps({"backend": "param2", "model": "param2-embedding", "dim": 2048, "count": 1}),
        encoding="utf-8",
    )
    (tmp_path / "query_cache.json").write_text(json.dumps(["farmer support"]), encoding="utf-8")
    np.save(tmp_path / "query_cache.npy", vecs)
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"not_sure_threshold": 0.35, "top_k": 5, "rate_limit_per_minute": 60}), encoding="utf-8")

    eng = SchemeSearchEngine(schemes_path=sp, data_dir=tmp_path, config_path=cfg)
    monkeypatch.setattr(main, "get_engine", lambda: eng)

    client = TestClient(main.app)
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert r_home.headers.get("x-content-type-options") == "nosniff"
    assert "Yojana Finder" in r_home.text

    r_status = client.get("/api/status")
    assert r_status.status_code == 200
    assert r_status.json()["record_count"] == 1

    r_states = client.get("/api/states")
    assert r_states.status_code == 200

    r_search = client.post("/api/search", json={"query": "farmer support", "lang": "en"})
    assert r_search.status_code == 200
    assert r_search.json()["not_sure"] is False
    assert r_search.json()["results"][0]["id"] == "pm-kisan"
