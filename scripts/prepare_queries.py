"""Pre-embed ~1,000 likely citizen queries so demo works even after API access ends."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.param2 import embed_texts, is_standin_active, is_submission_mode

STATES = [
    "Maharashtra", "Bihar", "Uttar Pradesh", "Madhya Pradesh", "Rajasthan",
    "Gujarat", "Tamil Nadu", "West Bengal", "Karnataka", "Kerala",
    "Jharkhand", "Odisha", "Haryana", "Punjab", "Assam", "Delhi",
]

OCCUPATIONS_EN = ["farmer", "widow", "student", "senior citizen", "street vendor", "artisan", "woman"]
NEEDS_EN = ["pension", "loan", "scholarship", "crop insurance", "free hospital treatment", "housing grant", "gas cylinder"]

OCCUPATIONS_HI = ["किसान", "विधवा महिला", "छात्र", "बुजुर्ग", "दुकानदार", "मजदूर"]
NEEDS_HI = ["पेंशन", "लोन", "छात्रवृत्ति", "फसल बीमा", "मुफ्त इलाज", "घर"]

OCCUPATIONS_MR = ["शेतकरी", "विधवा महिला", "विद्यार्थी", "ज्येष्ठ नागरिक", "कामगार"]
NEEDS_MR = ["पेन्शन", "कर्ज", "शिष्यवृत्ती", "पीक विमा", "मोफत उपचार", "घरकुल"]


def build_queries() -> list[str]:
    seen: set[str] = set()
    queries: list[str] = []

    def add(q: str) -> None:
        norm = " ".join(q.strip().split()).lower()
        if norm and norm not in seen:
            seen.add(norm)
            queries.append(norm)

    for line in open(ROOT / "eval" / "questions.jsonl", encoding="utf-8"):
        if line.strip():
            add(json.loads(line)["query"])

    # UI example queries
    for ex in [
        "widow, 2 children, small farm in Bihar",
        "मैं 60 साल का किसान हूँ, पेंशन चाहिए",
        "मी महाराष्ट्रातील शेतकरी आहे, पीक विमा हवा आहे",
        "street vendor needing 10000 loan",
        "गरीब परिवार के लिए 5 लाख तक मुफ्त इलाज",
    ]:
        add(ex)

    for st in STATES:
        for occ in OCCUPATIONS_EN:
            for need in NEEDS_EN[:4]:
                add(f"{occ} in {st} needs {need}")
        for occ in OCCUPATIONS_HI[:4]:
            for need in NEEDS_HI[:4]:
                add(f"{st} में {occ} को {need} चाहिए")
        for occ in OCCUPATIONS_MR[:3]:
            for need in NEEDS_MR[:4]:
                add(f"{st} मधील {occ} साठी {need} योजना")

    return queries[:1050]


def main() -> None:
    if is_submission_mode() and is_standin_active():
        raise SystemExit("Refusing to cache stand-in query vectors in SUBMISSION_MODE=1")

    queries = build_queries()
    print(f"Preparing {len(queries)} cached queries (standin={is_standin_active()})...")
    vecs_list = []
    batch_size = 32
    for i in range(0, len(queries), batch_size):
        vecs = embed_texts(queries[i : i + batch_size], kind="cache").astype(np.float16)
        vecs_list.append(vecs)
    all_vecs = np.vstack(vecs_list)

    (ROOT / "data" / "query_cache.json").write_text(
        json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    np.save(ROOT / "data" / "query_cache.npy", all_vecs)
    print(f"Saved {len(queries)} prepared queries to data/query_cache.json + .npy")


if __name__ == "__main__":
    main()
