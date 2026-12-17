"""Submission compliance audit script for BharatGen Embeddathon 2026."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATTERNS = [
    r"\bimport\s+openai\b",
    r"\bfrom\s+openai\b",
    r"\bimport\s+anthropic\b",
    r"\bfrom\s+anthropic\b",
    r"\btransformers\b",
    r"\bsentence_transformers\b",
    r"\bSpeechRecognition\b",
    r"\bspeechSynthesis\b",
    r"\bgoogletrans\b",
    r"\bdeep_translator\b",
    r"\blangdetect\b",
    r"api\.openai\.com",
    r"generativelanguage\.googleapis\.com",
]

SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9]{16,}\b")


def main() -> int:
    failures: list[str] = []

    # 1. Scan app/ and scripts/ for forbidden AI/speech/translation patterns
    for folder in [ROOT / "app", ROOT / "scripts"]:
        for p in folder.rglob("*"):
            if not p.is_file() or p.name == "check_submission.py":
                continue
            if p.suffix not in {".py", ".js", ".html", ".css"}:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            for pat in FORBIDDEN_PATTERNS:
                if re.search(pat, text):
                    failures.append(f"Forbidden pattern '{pat}' found in {p.relative_to(ROOT)}")

    # 2. Check git-tracked files for leaked API keys
    try:
        tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    except Exception:
        tracked = []
    for rel in tracked:
        p = ROOT / rel
        if p.is_file() and p.suffix in {".py", ".js", ".html", ".css", ".md", ".json", ".jsonl", ".txt", ".env"}:
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(txt):
                failures.append(f"Potential API key string found in tracked file: {rel}")

    # 3. Check vectors_meta.json and vector/corpus counts
    meta_path = ROOT / "data" / "vectors_meta.json"
    schemes_path = ROOT / "data" / "schemes.jsonl"
    if not meta_path.exists():
        failures.append("Missing data/vectors_meta.json (corpus not embedded yet)")
    else:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("backend") == "standin":
            failures.append("data/vectors_meta.json shows backend='standin' (must be real Param 2)")
        shard_files = sorted((ROOT / "data").glob("vectors_*.npy"))
        if not shard_files:
            failures.append("No data/vectors_*.npy shards found")
        else:
            vec_count = sum(np.load(s).shape[0] for s in shard_files)
            scheme_count = sum(1 for l in open(schemes_path, encoding="utf-8") if l.strip())
            if vec_count != scheme_count:
                failures.append(f"Vector count ({vec_count}) != scheme count ({scheme_count})")

    # 4. Check README.md has no TODOs in call table
    readme = ROOT / "README.md"
    if not readme.exists():
        failures.append("Missing README.md")
    else:
        rtxt = readme.read_text(encoding="utf-8")
        if "TODO" in rtxt:
            failures.append("README.md still contains TODO")

    if failures:
        print("SUBMISSION CHECK FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1

    print("ALL SUBMISSION CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
