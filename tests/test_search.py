"""Unit tests for app/search.py (cosine order, filters, not-sure cutoff, BM25, cache)."""
from __future__ import annotations

import json
import numpy as np

from app.search import SchemeSearchEngine, UserFacts, passes_hard_filters


def _make_mini_corpus(tmp_path):
    schemes = [
        {
            "id": "s1",
            "name": "Bihar Widow Farmer Support",
            "state": "Bihar",
            "ministry": "Agriculture",
            "tags": "farmer",
            "description": "Support for widow farmers in Bihar",
            "benefits": "Rs 6000 per year",
            "benefit_one_liner": "Rs 6000 per year.",
            "eligibility_text": "Widow farmers aged 18 to 60 in Bihar",
            "documents": ["Aadhaar"],
            "official_url": "https://example.gov.in/s1",
            "apply_url": "https://example.gov.in/s1",
            "min_age": 18,
            "max_age": 60,
            "gender": "female",
            "category": ["SC", "ST"],
            "income_limit": 200000,
            "occupation": "farmer",
        },
        {
            "id": "s2",
            "name": "Central All-Citizen Pension",
            "state": "Central",
            "ministry": "Social Justice",
            "tags": "pension",
            "description": "National pension scheme for all citizens",
            "benefits": "Monthly pension",
            "benefit_one_liner": "Monthly pension.",
            "eligibility_text": "Open to all Indian citizens",
            "documents": ["Aadhaar"],
            "official_url": "https://example.gov.in/s2",
            "apply_url": "https://example.gov.in/s2",
            "min_age": "unknown",
            "max_age": "unknown",
            "gender": "unknown",
            "category": "unknown",
            "income_limit": "unknown",
            "occupation": "unknown",
        },
        {
            "id": "s3",
            "name": "Student Scholarship Scheme",
            "state": "Central",
            "ministry": "Education",
            "tags": "student",
            "description": "Scholarship for college students",
            "benefits": "Tuition fee waiver",
            "benefit_one_liner": "Tuition fee waiver.",
            "eligibility_text": "College students",
            "documents": ["ID Card"],
            "official_url": "https://example.gov.in/s3",
            "apply_url": "https://example.gov.in/s3",
            "min_age": "unknown",
            "max_age": "unknown",
            "gender": "unknown",
            "category": "unknown",
            "income_limit": "unknown",
            "occupation": "student",
        },
    ]
    sp = tmp_path / "schemes.jsonl"
    sp.write_text("\n".join(json.dumps(s) for s in schemes), encoding="utf-8")

    # Orthogonal unit vectors: s1=[1,0,...], s2=[0,1,...], s3=[0,0,0,1,...]
    vecs = np.zeros((3, 2048), dtype=np.float16)
    vecs[0, 0] = 1.0
    vecs[1, 1] = 1.0
    vecs[2, 3] = 1.0
    np.save(tmp_path / "vectors_000.npy", vecs)
    (tmp_path / "vectors_meta.json").write_text(
        json.dumps({"backend": "param2", "model": "param2-embedding", "dim": 2048, "count": 3}),
        encoding="utf-8",
    )
    # Query cache: "widow farmer" -> [1, 0, ...], "offtopic" -> [0, 0, 1, ...]
    (tmp_path / "query_cache.json").write_text(json.dumps(["widow farmer", "offtopic"]), encoding="utf-8")
    qvecs = np.zeros((2, 2048), dtype=np.float16)
    qvecs[0, 0] = 1.0
    qvecs[1, 2] = 1.0
    np.save(tmp_path / "query_cache.npy", qvecs)

    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"not_sure_threshold": 0.4, "top_k": 5}), encoding="utf-8")
    return sp, cfg


def test_unknown_never_excludes():
    s = {
        "state": "unknown",
        "min_age": "unknown",
        "max_age": "unknown",
        "gender": "unknown",
        "category": "unknown",
        "income_limit": "unknown",
        "occupation": "unknown",
    }
    assert passes_hard_filters(
        s, UserFacts(state="Bihar", age=70, gender="male", category="OBC", income=900000, occupation="student")
    )


def test_search_cosine_filters_and_notsure(tmp_path, monkeypatch):
    monkeypatch.setenv("SUBMISSION_MODE", "0")
    sp, cfg = _make_mini_corpus(tmp_path)
    eng = SchemeSearchEngine(schemes_path=sp, data_dir=tmp_path, config_path=cfg)

    # Cache hit + exact match -> s1
    res = eng.search("widow farmer", facts=UserFacts(state="Bihar", age=30, gender="female", category="SC"))
    assert res["cache_hit"] is True
    assert res["not_sure"] is False
    assert res["results"][0]["id"] == "s1"

    # Hard filter excludes s1 when gender=male, falls back to s2 (score 0.0 < threshold -> not_sure)
    res_male = eng.search("widow farmer", facts=UserFacts(gender="male"))
    assert res_male["not_sure"] is True

    # Off-topic query -> score 0.0 -> not_sure
    res_off = eng.search("offtopic")
    assert res_off["not_sure"] is True
    assert res_off["results"] == []

    # BM25 word search finds s1 with Keyword relevance label
    assert res["bm25_results"][0]["id"] == "s1"
    assert any("Keyword relevance" in w for w in res["bm25_results"][0]["why_matched"])

    # Unsafe javascript: URL is stripped in _format_card
    bad_card = eng._format_card(
        {"id": "x", "name": "**Bold** Scheme", "official_url": "javascript:alert(1)", "apply_url": "javascript:alert(1)"},
        0.9,
        UserFacts(),
    )
    assert bad_card["name"] == "Bold Scheme"
    assert bad_card["official_url"] == ""
    assert bad_card["apply_url"] == ""
