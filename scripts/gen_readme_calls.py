"""Summarize logs/model_calls.jsonl into a Markdown table for README.md."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "logs" / "model_calls.jsonl"


def build_calls_table() -> str:
    if not LOG_PATH.exists():
        return "| Purpose (`kind`) | Backend | Calls | Texts Embedded | Total Chars | Avg Latency | Status |\n|---|---|---|---|---|---|---|\n| *(no calls logged yet)* | - | 0 | 0 | 0 | - | - |"

    agg = defaultdict(lambda: {"calls": 0, "texts": 0, "chars": 0, "lat": 0.0, "ok": 0})
    for line in open(LOG_PATH, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        key = (r.get("kind", "unknown"), r.get("backend", "unknown"))
        agg[key]["calls"] += 1
        agg[key]["texts"] += int(r.get("num_texts", 0))
        agg[key]["chars"] += int(r.get("total_chars", 0))
        agg[key]["lat"] += float(r.get("latency_s", 0.0))
        if str(r.get("status", "")).startswith("ok"):
            agg[key]["ok"] += 1

    lines = [
        "| Purpose (`kind`) | Backend | Calls | Texts Embedded | Total Chars | Avg Latency | Success Rate |",
        "|---|---|---|---|---|---|---|",
    ]
    for (kind, backend), v in sorted(agg.items()):
        avg_lat = v["lat"] / v["calls"] if v["calls"] else 0.0
        rate = f"{v['ok']}/{v['calls']}"
        lines.append(
            f"| `{kind}` | `{backend}` | {v['calls']} | {v['texts']:,} | {v['chars']:,} | {avg_lat:.2f}s | {rate} |"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(build_calls_table())
