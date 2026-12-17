"""Embed all schemes in data/schemes.jsonl once offline, resumable, sharded < 40 MB."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.param2 import embed_texts, is_standin_active, is_submission_mode

SCHEMES_PATH = ROOT / "data" / "schemes.jsonl"
CHECKPOINT_PATH = ROOT / "data" / ".embed_checkpoint.npy"
META_PATH = ROOT / "data" / "vectors_meta.json"
CONFIG_PATH = ROOT / "config.json"


def format_corpus_text(s: dict, mode: str) -> str:
    if mode == "A_name_desc":
        return f"{s['name']}. {s['description']}"[:600]
    if mode == "B_name_desc_elig":
        return f"{s['name']} ({s['state']}). {s['description']} Eligibility: {s['eligibility_text']}"[:800]
    return (
        f"{s['name']} ({s['state']}, {s['ministry']}). "
        f"Benefits: {s['benefits']} Eligibility: {s['eligibility_text']}"
    )[:800]


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    dim = int(cfg.get("embedding_dim", 2048))
    batch_size = int(cfg.get("batch_size", 32))
    mode = cfg.get("corpus_field_mode", "C_name_benefits_elig")

    if is_submission_mode() and is_standin_active():
        raise SystemExit("Refusing to embed with stand-in when SUBMISSION_MODE=1")

    schemes = [json.loads(l) for l in open(SCHEMES_PATH, encoding="utf-8") if l.strip()]
    n = len(schemes)

    # Resume from checkpoint if matching length
    if CHECKPOINT_PATH.exists():
        arr = np.load(CHECKPOINT_PATH)
        if arr.shape == (n, dim):
            done_mask = np.linalg.norm(arr, axis=1) > 0
            start_idx = int(np.argmin(done_mask)) if not done_mask.all() else n
        else:
            arr = np.zeros((n, dim), dtype=np.float16)
            start_idx = 0
    else:
        arr = np.zeros((n, dim), dtype=np.float16)
        start_idx = 0

    print(f"Embedding {n} schemes starting at index {start_idx} (mode={mode}, standin={is_standin_active()})")
    for i in range(start_idx, n, batch_size):
        batch = schemes[i : i + batch_size]
        texts = [format_corpus_text(s, mode) for s in batch]
        vecs = embed_texts(texts, kind="corpus").astype(np.float16)
        arr[i : i + len(batch)] = vecs
        np.save(CHECKPOINT_PATH, arr)
        if (i // batch_size) % 10 == 0 or i + len(batch) >= n:
            print(f"  Embedded {min(i + len(batch), n)}/{n}")

    # Remove old shards and write shards < 38 MB each
    for old in (ROOT / "data").glob("vectors_*.npy"):
        old.unlink()

    bytes_per_row = dim * 2  # float16
    max_rows_per_shard = max(1, (38 * 1024 * 1024) // bytes_per_row)
    shard_files = []
    for shard_idx, s_start in enumerate(range(0, n, max_rows_per_shard)):
        shard = arr[s_start : s_start + max_rows_per_shard]
        shard_path = ROOT / "data" / f"vectors_{shard_idx:03d}.npy"
        np.save(shard_path, shard)
        shard_files.append(shard_path.name)

    if CHECKPOINT_PATH.exists():
        CHECKPOINT_PATH.unlink()

    meta = {
        "backend": "standin" if is_standin_active() else "param2",
        "model": cfg.get("model", "param2-embedding"),
        "dim": dim,
        "dtype": "float16",
        "count": n,
        "field_mode": mode,
        "shards": shard_files,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "cost_inr": 0.0,
    }
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Saved {len(shard_files)} shard(s) and {META_PATH.name}")


if __name__ == "__main__":
    main()
