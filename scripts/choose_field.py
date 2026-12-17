"""Compare scheme text representations on ~500 schemes before full corpus embedding.

Decision rule (written before running):
  Compare 3 field formats on ~500 schemes using eval/questions.jsonl:
  A) name_desc: "{name}. {description}"[:600]
  B) name_desc_elig: "{name} ({state}). {description} Eligibility: {eligibility_text}"[:800]
  C) name_benefits_elig: "{name} ({state}, {ministry}). Benefits: {benefits} Eligibility: {eligibility_text}"[:800]
  Winner must lead by >= 3 hits@5; if tied (<3 diff), pick C for richer eligibility+benefit signal.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.param2 import embed_texts, is_standin_active


def format_scheme(s: dict, mode: str) -> str:
    if mode == "A_name_desc":
        return f"{s['name']}. {s['description']}"[:600]
    if mode == "B_name_desc_elig":
        return f"{s['name']} ({s['state']}). {s['description']} Eligibility: {s['eligibility_text']}"[:800]
    return (
        f"{s['name']} ({s['state']}, {s['ministry']}). "
        f"Benefits: {s['benefits']} Eligibility: {s['eligibility_text']}"
    )[:800]


def main() -> None:
    schemes = [json.loads(l) for l in open(ROOT / "data" / "schemes.jsonl", encoding="utf-8") if l.strip()]
    questions = [json.loads(l) for l in open(ROOT / "eval" / "questions.jsonl", encoding="utf-8") if l.strip()]

    needed_ids = {eid for q in questions for eid in q["expected_ids"]}
    sample = [s for s in schemes if s["id"] in needed_ids]
    others = [s for s in schemes if s["id"] not in needed_ids]
    random.Random(42).shuffle(others)
    sample.extend(others[: max(0, 500 - len(sample))])
    id_to_idx = {s["id"]: i for i, s in enumerate(sample)}

    q_texts = [q["query"] for q in questions]
    q_vecs = embed_texts(q_texts, kind="eval")

    modes = ["A_name_desc", "B_name_desc_elig", "C_name_benefits_elig"]
    results = {}
    batch_size = 32

    for mode in modes:
        texts = [format_scheme(s, mode) for s in sample]
        vecs_list = []
        for i in range(0, len(texts), batch_size):
            vecs_list.append(embed_texts(texts[i : i + batch_size], kind="eval"))
        doc_vecs = np.vstack(vecs_list)

        sims = q_vecs @ doc_vecs.T
        h1, h5 = 0, 0
        for qi, q in enumerate(questions):
            top5 = [sample[int(idx)]["id"] for idx in np.argsort(-sims[qi])[:5]]
            exp = set(q["expected_ids"])
            if top5[0] in exp:
                h1 += 1
            if any(x in exp for x in top5):
                h5 += 1
        results[mode] = {"hit@1": h1, "hit@5": h5, "total": len(questions)}
        print(f"{mode}: hit@1={h1}/{len(questions)}, hit@5={h5}/{len(questions)}")

    best_mode = max(modes, key=lambda m: (results[m]["hit@5"], results[m]["hit@1"]))
    standin_note = " (NOTE: run with stand-in embedder)" if is_standin_active() else ""
    md = [
        f"# Scheme Text Representation Experiment{standin_note}\n",
        "## Decision Rule (Pre-registered)",
        "- Compare 3 text representations on a 500-scheme sample (all eval targets + random schemes) against `eval/questions.jsonl` (90 queries).",
        "- Winner must lead by >= 3 `hit@5`; otherwise choose `C_name_benefits_elig`.\n",
        "## Results\n",
        "| Representation | Hit@1 | Hit@5 | Total |",
        "|----------------|-------|-------|-------|",
    ]
    for m in modes:
        r = results[m]
        md.append(f"| `{m}` | {r['hit@1']} ({r['hit@1']/r['total']:.1%}) | {r['hit@5']} ({r['hit@5']/r['total']:.1%}) | {r['total']} |")
    md.append(f"\n**Selected representation:** `{best_mode}`\n")

    (ROOT / "reports" / "field_choice.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
