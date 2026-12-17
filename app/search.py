"""Semantic search (Param 2 cosine in numpy) + hard-rule filters + BM25 comparison."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from app.param2 import embed_texts, is_standin_active, is_submission_mode

ROOT = Path(__file__).resolve().parent.parent
SCHEMES_PATH = ROOT / "data" / "schemes.jsonl"
META_PATH = ROOT / "data" / "vectors_meta.json"
CONFIG_PATH = ROOT / "config.json"
CACHE_TEXTS_PATH = ROOT / "data" / "query_cache.json"
CACHE_VECS_PATH = ROOT / "data" / "query_cache.npy"

_TOKEN_RE = re.compile(r"[a-zA-Z0-9\u0900-\u097F]+")


def tokenize(text: str) -> list[str]:
    """Simple Unicode-aware word tokenizer for BM25."""
    return _TOKEN_RE.findall(text.lower())


@dataclass
class UserFacts:
    state: str | None = None
    age: int | None = None
    gender: str | None = None
    category: str | None = None
    income: int | None = None
    occupation: str | None = None


def passes_hard_filters(scheme: dict[str, Any], facts: UserFacts) -> bool:
    """Return True unless a clearly stated rule excludes the person.

    'unknown' NEVER excludes a scheme.
    """
    if facts.state and facts.state.lower() not in {"any", "all", "unknown", ""}:
        s_state = str(scheme.get("state", "unknown"))
        if s_state not in {"Central", "unknown"} and s_state.lower() != facts.state.lower():
            return False

    if facts.age is not None:
        min_a = scheme.get("min_age", "unknown")
        max_a = scheme.get("max_age", "unknown")
        if isinstance(min_a, int) and facts.age < min_a:
            return False
        if isinstance(max_a, int) and facts.age > max_a:
            return False

    if facts.gender and facts.gender.lower() in {"female", "male"}:
        s_gender = str(scheme.get("gender", "unknown")).lower()
        if s_gender not in {"all", "unknown", facts.gender.lower()}:
            return False

    if facts.category and facts.category in {"SC", "ST", "OBC", "General"}:
        s_cat = scheme.get("category", "unknown")
        if isinstance(s_cat, list) and s_cat and facts.category not in s_cat:
            return False

    if facts.income is not None:
        s_inc = scheme.get("income_limit", "unknown")
        if isinstance(s_inc, int) and facts.income > s_inc:
            return False

    if facts.occupation and facts.occupation.lower() not in {"any", "unknown", ""}:
        s_occ = str(scheme.get("occupation", "unknown")).lower()
        if s_occ != "unknown" and s_occ != facts.occupation.lower():
            return False

    return True


def build_why_matched(scheme: dict[str, Any], facts: UserFacts, score: float) -> list[str]:
    """Generate transparent, non-AI reasons explaining why the scheme matched."""
    reasons = [f"Meaning similarity: {score:.2f}"]
    s_state = scheme.get("state", "unknown")
    if s_state == "Central":
        reasons.append("Central scheme (all India)")
    elif facts.state and s_state.lower() == facts.state.lower():
        reasons.append(f"State scheme: {s_state}")
    if facts.gender and scheme.get("gender") == facts.gender.lower():
        reasons.append(f"Targeted for {facts.gender.lower()} applicants")
    if facts.category and isinstance(scheme.get("category"), list) and facts.category in scheme["category"]:
        reasons.append(f"Includes {facts.category} category")
    if facts.occupation and scheme.get("occupation") == facts.occupation.lower():
        reasons.append(f"For {facts.occupation.lower()}")
    return reasons


class SchemeSearchEngine:
    """In-memory numpy cosine + BM25 search engine over cleaned schemes."""

    def __init__(
        self,
        schemes_path: Path = SCHEMES_PATH,
        data_dir: Path | None = None,
        config_path: Path = CONFIG_PATH,
    ) -> None:
        self.data_dir = data_dir or schemes_path.parent
        self.config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
        self.schemes: list[dict[str, Any]] = []
        with open(schemes_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    self.schemes.append(json.loads(line))

        # Load sharded vectors if present
        self.vectors: np.ndarray | None = None
        self.vectors_meta: dict[str, Any] = {}
        meta_file = self.data_dir / "vectors_meta.json"
        if meta_file.exists():
            self.vectors_meta = json.loads(meta_file.read_text(encoding="utf-8"))
        shard_files = sorted(self.data_dir.glob("vectors_*.npy"))
        if shard_files:
            if is_submission_mode() and self.vectors_meta.get("backend") == "standin":
                raise RuntimeError("Stand-in corpus vectors are forbidden in SUBMISSION_MODE=1")
            arrays = [np.load(p).astype(np.float32) for p in shard_files]
            self.vectors = np.vstack(arrays)
            if len(self.vectors) != len(self.schemes):
                raise RuntimeError(
                    f"Vector count ({len(self.vectors)}) != scheme count ({len(self.schemes)})"
                )

        # Build BM25 index
        corpus_tokens = [
            tokenize(
                f"{s.get('name', '')} {s.get('state', '')} {s.get('tags', '')} "
                f"{s.get('description', '')} {s.get('benefits', '')} {s.get('eligibility_text', '')}"
            )
            for s in self.schemes
        ]
        self.bm25 = BM25Okapi(corpus_tokens)

        # Load prepared-query cache if present
        self.query_cache: dict[str, int] = {}
        self.cache_vectors: np.ndarray | None = None
        c_texts = self.data_dir / "query_cache.json"
        c_vecs = self.data_dir / "query_cache.npy"
        if c_texts.exists() and c_vecs.exists():
            keys = json.loads(c_texts.read_text(encoding="utf-8"))
            self.query_cache = {k: idx for idx, k in enumerate(keys)}
            self.cache_vectors = np.load(c_vecs).astype(np.float32)

    def status(self) -> dict[str, Any]:
        return {
            "record_count": len(self.schemes),
            "vectors_loaded": self.vectors is not None,
            "vector_backend": self.vectors_meta.get("backend", "none"),
            "model": self.vectors_meta.get("model", self.config.get("model", "param2-embedding")),
            "embedding_dim": self.vectors_meta.get("dim", self.config.get("embedding_dim", 2048)),
            "standin_active": is_standin_active() or self.vectors_meta.get("backend") == "standin",
            "submission_mode": is_submission_mode(),
            "not_sure_threshold": float(self.config.get("not_sure_threshold", 0.38)),
            "prepared_cache_count": len(self.query_cache),
        }

    def _format_card(self, scheme: dict[str, Any], score: float, facts: UserFacts) -> dict[str, Any]:
        return {
            "id": scheme["id"],
            "name": scheme["name"],
            "state": scheme["state"],
            "ministry": scheme["ministry"],
            "benefit_one_liner": scheme["benefit_one_liner"],
            "eligibility_text": scheme["eligibility_text"],
            "documents": scheme["documents"],
            "official_url": scheme["official_url"],
            "apply_url": scheme["apply_url"],
            "score": round(float(score), 4),
            "why_matched": build_why_matched(scheme, facts, score),
        }

    def search(
        self,
        query: str,
        facts: UserFacts | None = None,
        top_k: int | None = None,
        threshold_override: float | None = None,
    ) -> dict[str, Any]:
        facts = facts or UserFacts()
        k = top_k or int(self.config.get("top_k", 5))
        threshold = (
            threshold_override
            if threshold_override is not None
            else float(self.config.get("not_sure_threshold", 0.38))
        )
        clean_q = " ".join(query.strip().split())
        if not clean_q:
            return {
                "not_sure": True,
                "reason": "empty_query",
                "results": [],
                "bm25_results": [],
                "top_score": 0.0,
                "cache_hit": False,
                "fallback_bm25_only": False,
            }

        # Precompute eligible mask
        eligible_mask = np.array(
            [passes_hard_filters(s, facts) for s in self.schemes], dtype=bool
        )

        # BM25 word search (always computed for side-by-side comparison)
        q_tokens = tokenize(clean_q)
        bm25_scores = self.bm25.get_scores(q_tokens) if q_tokens else np.zeros(len(self.schemes))
        bm25_masked = np.where(eligible_mask, bm25_scores, -1e9)
        bm25_top_idx = np.argsort(-bm25_masked)[:k]
        bm25_results = [
            self._format_card(self.schemes[int(idx)], float(bm25_scores[int(idx)]), facts)
            for idx in bm25_top_idx
            if eligible_mask[int(idx)] and bm25_scores[int(idx)] > 0
        ]

        # Semantic search via Param 2 (or prepared-query cache)
        cache_hit = False
        fallback_bm25_only = False
        q_vec: np.ndarray | None = None

        norm_key = clean_q.lower()
        if norm_key in self.query_cache and self.cache_vectors is not None:
            q_vec = self.cache_vectors[self.query_cache[norm_key]]
            cache_hit = True
        elif self.vectors is not None:
            try:
                q_vec = embed_texts([clean_q], kind="query")[0]
            except Exception:
                fallback_bm25_only = True

        if q_vec is None or self.vectors is None:
            return {
                "not_sure": len(bm25_results) == 0,
                "reason": "api_unavailable_bm25_fallback" if fallback_bm25_only else "no_vectors",
                "results": [],
                "bm25_results": bm25_results,
                "top_score": 0.0,
                "cache_hit": cache_hit,
                "fallback_bm25_only": True,
            }

        cos_scores = self.vectors @ q_vec
        masked_scores = np.where(eligible_mask, cos_scores, -1e9)
        top_indices = np.argsort(-masked_scores)[:k]

        valid_indices = [int(i) for i in top_indices if eligible_mask[int(i)]]
        top_score = float(cos_scores[valid_indices[0]]) if valid_indices else 0.0

        if not valid_indices or top_score < threshold:
            return {
                "not_sure": True,
                "reason": "below_threshold" if valid_indices else "no_eligible_schemes",
                "results": [],
                "bm25_results": bm25_results,
                "top_score": round(top_score, 4),
                "cache_hit": cache_hit,
                "fallback_bm25_only": False,
            }

        results = [
            self._format_card(self.schemes[idx], float(cos_scores[idx]), facts)
            for idx in valid_indices
        ]
        return {
            "not_sure": False,
            "reason": "ok",
            "results": results,
            "bm25_results": bm25_results,
            "top_score": round(top_score, 4),
            "cache_hit": cache_hit,
            "fallback_bm25_only": False,
        }
