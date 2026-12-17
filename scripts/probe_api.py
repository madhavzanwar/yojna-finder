"""Probe script to discover and verify the BharatGen Param 2 Embedding API endpoint and response shape."""
import json
import os
import time
from pathlib import Path

import httpx

# Load .env manually (no external dependency needed)
env_path = Path(__file__).resolve().parent.parent / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

API_KEY = os.environ.get("BHARATGEN_API_KEY", "")
if not API_KEY:
    raise SystemExit("BHARATGEN_API_KEY not set")

CANDIDATE_URLS = [
    "https://api.bharatgen.com/v1/embeddings",
    "https://api.bharatgen.ai/v1/embeddings",
    "https://api.bharatgen.in/v1/embeddings",
    "https://api.bharatgen.org/v1/embeddings",
    "https://inference.bharatgen.com/v1/embeddings",
    "https://platform.bharatgen.com/v1/embeddings",
    "https://portal.bharatgen.com/v1/embeddings",
    "https://embeddathon.bharatgen.com/v1/embeddings",
    "https://bharatgen.com/api/v1/embeddings",
]

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "User-Agent": "YojanaFinder/1.0 (BharatGen-Embeddathon-2026)",
}

PAYLOAD = {
    "model": "param2-embedding",
    "input": ["widow farmer in Bihar"],
}


def main():
    results = []
    for url in CANDIDATE_URLS:
        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, headers=HEADERS, json=PAYLOAD)
            dt = time.perf_counter() - t0
            entry = {
                "url": url,
                "status_code": resp.status_code,
                "latency_s": round(dt, 3),
            }
            if resp.status_code == 200:
                data = resp.json()
                emb = data.get("data", [{}])[0].get("embedding", [])
                entry["model_returned"] = data.get("model")
                entry["keys"] = list(data.keys())
                entry["usage"] = data.get("usage")
                entry["embedding_dim"] = len(emb)
                entry["embedding_norm_sample"] = round(sum(x * x for x in emb) ** 0.5, 6) if emb else None
                results.append(entry)
                print(f"SUCCESS {url} -> dim={len(emb)}, latency={dt:.2f}s")
                break
            else:
                entry["body_preview"] = resp.text[:200]
                results.append(entry)
                print(f"FAIL {url} -> {resp.status_code} ({dt:.2f}s): {resp.text[:100]}")
        except Exception as e:
            dt = time.perf_counter() - t0
            results.append({"url": url, "error": str(e), "latency_s": round(dt, 3)})
            print(f"ERR {url} -> {type(e).__name__}: {e}")

    Path("reports").mkdir(exist_ok=True)
    md = ["# BharatGen Param 2 API Probe\n", "## Probe Results\n", "```json\n" + json.dumps(results, indent=2) + "\n```\n"]
    Path("reports/api_probe.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
