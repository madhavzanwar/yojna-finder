"""Clean raw scheme CSV into data/schemes.jsonl and data/clean_stats.json."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.parsers import (
    is_valid_url,
    normalize_state,
    parse_age_bounds,
    parse_category,
    parse_documents,
    parse_gender,
    parse_income_limit,
    parse_occupation,
    strip_html,
)

RAW_CSV = ROOT / "data" / "raw" / "Schemes.csv"
OUT_JSONL = ROOT / "data" / "schemes.jsonl"
OUT_STATS = ROOT / "data" / "clean_stats.json"


def one_line_summary(text: str, max_len: int = 180) -> str:
    """Extract a concise one-line benefit summary."""
    if not text:
        return ""
    first = text.split(". ")[0].strip()
    if len(first) <= max_len:
        return first if first.endswith(".") else first + "."
    return first[: max_len - 1].rstrip() + "…"


def clean_row(row: dict[str, str]) -> dict | None:
    """Clean one raw CSV row into a structured scheme dict, or None if invalid."""
    name = strip_html(row.get("name"))
    description = strip_html(row.get("description"))
    benefits = strip_html(row.get("benefits"))
    eligibility_text = strip_html(row.get("eligibility_text"))

    if not name or (not description and not benefits):
        return None

    slug = strip_html(row.get("slug")) or name.lower().replace(" ", "-")[:60]
    state = normalize_state(row.get("state"))
    ministry = strip_html(row.get("ministry")) or "unknown"
    department = strip_html(row.get("department")) or "unknown"
    category_tag = strip_html(row.get("category")) or "unknown"
    beneficiary_type = strip_html(row.get("beneficiary_type"))

    official_url = strip_html(row.get("official_url"))
    apply_url = strip_html(row.get("apply_url"))
    if not is_valid_url(official_url):
        official_url = apply_url if is_valid_url(apply_url) else ""
    if not is_valid_url(apply_url):
        apply_url = official_url
    if not official_url:
        return None

    min_age, max_age = parse_age_bounds(
        row.get("eligibility_age_min"), row.get("eligibility_age_max"), eligibility_text
    )
    gender = parse_gender(row.get("eligibility_gender"), eligibility_text)
    social_category = parse_category(row.get("eligibility_caste"))
    income_limit = parse_income_limit(row.get("eligibility_income_max"), eligibility_text)
    occupation = parse_occupation(name, eligibility_text, beneficiary_type)
    documents = parse_documents(row.get("documents_required"))

    return {
        "id": slug,
        "name": name,
        "state": state,
        "ministry": ministry,
        "department": department,
        "tags": category_tag,
        "description": description,
        "benefits": benefits,
        "benefit_one_liner": one_line_summary(benefits or description),
        "eligibility_text": eligibility_text,
        "documents": documents,
        "official_url": official_url,
        "apply_url": apply_url,
        "min_age": min_age,
        "max_age": max_age,
        "gender": gender,
        "category": social_category,
        "income_limit": income_limit,
        "occupation": occupation,
    }


def main() -> None:
    if not RAW_CSV.exists():
        raise SystemExit(f"Missing raw dataset: {RAW_CSV}")

    OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)
    seen_ids: set[str] = set()
    seen_name_state: set[tuple[str, str]] = set()

    total_raw = 0
    dropped_empty = 0
    dropped_dup = 0
    schemes: list[dict] = []

    with open(RAW_CSV, encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            total_raw += 1
            cleaned = clean_row(row)
            if cleaned is None:
                dropped_empty += 1
                continue
            ns_key = (cleaned["name"].lower(), cleaned["state"].lower())
            if cleaned["id"] in seen_ids or ns_key in seen_name_state:
                dropped_dup += 1
                continue
            seen_ids.add(cleaned["id"])
            seen_name_state.add(ns_key)
            schemes.append(cleaned)

    with open(OUT_JSONL, "w", encoding="utf-8") as f:
        for s in schemes:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    state_counts = Counter(s["state"] for s in schemes)
    ministry_counts = Counter(s["ministry"] for s in schemes)
    filled = {
        "min_age": sum(1 for s in schemes if s["min_age"] != "unknown"),
        "max_age": sum(1 for s in schemes if s["max_age"] != "unknown"),
        "gender_restricted": sum(1 for s in schemes if s["gender"] in {"female", "male"}),
        "category_restricted": sum(1 for s in schemes if s["category"] != "unknown"),
        "income_limit": sum(1 for s in schemes if s["income_limit"] != "unknown"),
        "occupation_restricted": sum(1 for s in schemes if s["occupation"] != "unknown"),
        "documents": sum(1 for s in schemes if len(s["documents"]) > 0),
    }

    stats = {
        "total_raw": total_raw,
        "dropped_empty_or_no_url": dropped_empty,
        "dropped_duplicates": dropped_dup,
        "total_clean": len(schemes),
        "fields_filled": filled,
        "by_state": dict(state_counts.most_common()),
        "top_ministries": dict(ministry_counts.most_common(25)),
    }
    OUT_STATS.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Cleaned {len(schemes)} / {total_raw} schemes (dropped empty={dropped_empty}, dup={dropped_dup})")


if __name__ == "__main__":
    main()
