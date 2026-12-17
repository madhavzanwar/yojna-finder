"""Evaluate semantic search vs BM25, off-topic rejection, and latency."""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.search import SchemeSearchEngine


def main() -> None:
    engine = SchemeSearchEngine()
    questions = [json.loads(l) for l in open(ROOT / "eval" / "questions.jsonl", encoding="utf-8") if l.strip()]
    offtopics = [json.loads(l) for l in open(ROOT / "eval" / "offtopic.jsonl", encoding="utf-8") if l.strip()]

    by_lang: dict[str, dict[str, int]] = defaultdict(
        lambda: {"n": 0, "sem_h1": 0, "sem_h5": 0, "bm25_h1": 0, "bm25_h5": 0}
    )
    latencies: list[float] = []
    in_scope_scores: list[float] = []
    failures: list[dict] = []
    review_rows: list[dict] = []

    for q in questions:
        t0 = time.perf_counter()
        res = engine.search(q["query"], threshold_override=0.0)
        latencies.append(time.perf_counter() - t0)
        in_scope_scores.append(res["top_score"])

        exp = set(q["expected_ids"])
        sem_ids = [r["id"] for r in res["results"]]
        bm25_ids = [r["id"] for r in res["bm25_results"]]

        lang_key = f"{q['lang']} ({q['script']})"
        st = by_lang[lang_key]
        st["n"] += 1
        sem_hit1 = bool(sem_ids and sem_ids[0] in exp)
        sem_hit5 = any(i in exp for i in sem_ids)
        bm25_hit1 = bool(bm25_ids and bm25_ids[0] in exp)
        bm25_hit5 = any(i in exp for i in bm25_ids)
        st["sem_h1"] += int(sem_hit1)
        st["sem_h5"] += int(sem_hit5)
        st["bm25_h1"] += int(bm25_hit1)
        st["bm25_h5"] += int(bm25_hit5)

        if not sem_hit5:
            failures.append({
                "id": q["id"],
                "lang": lang_key,
                "query": q["query"],
                "expected": q["expected_ids"],
                "got_top3": sem_ids[:3],
                "top_score": res["top_score"],
            })

        review_rows.append({
            "id": q["id"],
            "lang": lang_key,
            "query": q["query"],
            "expected_ids": "|".join(q["expected_ids"]),
            "sem_top1": sem_ids[0] if sem_ids else "",
            "sem_top5": "|".join(sem_ids),
            "top_score": res["top_score"],
            "sem_hit5": sem_hit5,
            "bm25_hit5": bm25_hit5,
            "human_mark": "",
        })

    # Off-topic evaluation
    off_scores: list[float] = []
    rejected = 0
    for oq in offtopics:
        res = engine.search(oq["query"])
        off_scores.append(res["top_score"])
        if res["not_sure"]:
            rejected += 1

    # Write manual review CSV only if it doesn't already have human marks
    csv_path = ROOT / "reports" / "manual_review.csv"
    has_marks = False
    if csv_path.exists():
        with open(csv_path, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("human_mark", "").strip():
                    has_marks = True
                    break
    if not has_marks:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(review_rows[0].keys()))
            writer.writeheader()
            writer.writerows(review_rows)

    tot_n = sum(v["n"] for v in by_lang.values())
    tot_sem1 = sum(v["sem_h1"] for v in by_lang.values())
    tot_sem5 = sum(v["sem_h5"] for v in by_lang.values())
    tot_bm1 = sum(v["bm25_h1"] for v in by_lang.values())
    tot_bm5 = sum(v["bm25_h5"] for v in by_lang.values())
    p50 = float(np.percentile(latencies, 50)) if latencies else 0.0
    p95 = float(np.percentile(latencies, 95)) if latencies else 0.0

    status = engine.status()
    lines = [
        "# Evaluation Draft\n",
        f"- **Backend:** `{status['vector_backend']}` (`{status['model']}`)",
        f"- **Stand-in active:** `{status['standin_active']}`",
        f"- **Corpus size:** {status['record_count']} schemes",
        f"- **Not-sure threshold:** {status['not_sure_threshold']}",
        f"- **Latency:** p50 = {p50:.3f}s, p95 = {p95:.3f}s\n",
        "## Results by Language & Script\n",
        "| Language / Script | N | Param 2 Hit@1 | Param 2 Hit@5 | BM25 Hit@1 | BM25 Hit@5 |",
        "|-------------------|---|---------------|---------------|------------|------------|",
    ]
    for k, v in sorted(by_lang.items()):
        n = v["n"]
        lines.append(
            f"| {k} | {n} | {v['sem_h1']} ({v['sem_h1']/n:.1%}) | {v['sem_h5']} ({v['sem_h5']/n:.1%}) "
            f"| {v['bm25_h1']} ({v['bm25_h1']/n:.1%}) | {v['bm25_h5']} ({v['bm25_h5']/n:.1%}) |"
        )
    lines.append(
        f"| **Total** | **{tot_n}** | **{tot_sem1} ({tot_sem1/tot_n:.1%})** | **{tot_sem5} ({tot_sem5/tot_n:.1%})** "
        f"| **{tot_bm1} ({tot_bm1/tot_n:.1%})** | **{tot_bm5} ({tot_bm5/tot_n:.1%})** |"
    )

    lines.extend([
        "\n## Off-Topic Rejection\n",
        f"- Rejected (`not_sure=True`): **{rejected}/{len(offtopics)}** ({rejected/len(offtopics):.1%})",
        f"- In-scope top-1 cosine range: min={min(in_scope_scores):.4f}, median={np.median(in_scope_scores):.4f}, max={max(in_scope_scores):.4f}",
        f"- Off-topic top-1 cosine range: min={min(off_scores):.4f}, median={np.median(off_scores):.4f}, max={max(off_scores):.4f}\n",
        "## Sample Failures (Verbatim)\n",
    ])
    for fl in failures[:10]:
        lines.append(f"- `{fl['id']}` ({fl['lang']}): \"{fl['query']}\" -> expected `{fl['expected']}`, got `{fl['got_top3']}` (score={fl['top_score']})")

    (ROOT / "reports" / "EVALUATION_DRAFT.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Eval complete: Param2 hit@5={tot_sem5}/{tot_n}, BM25 hit@5={tot_bm5}/{tot_n}, off-topic rejected={rejected}/{len(offtopics)}")


if __name__ == "__main__":
    main()
