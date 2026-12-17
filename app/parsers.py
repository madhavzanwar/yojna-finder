"""Conservative deterministic parsers for scheme text and eligibility fields.

Rule: Never invent eligibility. When a constraint is not clearly stated,
return "unknown" so hard-rule filtering never wrongly excludes a citizen.
"""
from __future__ import annotations

import html
import json
import re
from typing import Any

_SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"</?[a-zA-Z][^>]*>")
_WHITESPACE_RE = re.compile(r"\s+")
_MD_BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_MD_PREFIX_RE = re.compile(r"(?:^|\s)[>#*-]{1,3}\s+")

STATE_ALIASES: dict[str, str] = {
    "central": "Central",
    "india": "Central",
    "all india": "Central",
    "pan india": "Central",
    "nct of delhi": "Delhi",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "orissa": "Odisha",
    "odisha": "Odisha",
    "pondicherry": "Puducherry",
    "puducherry": "Puducherry",
    "jammu & kashmir": "Jammu and Kashmir",
    "jammu and kashmir": "Jammu and Kashmir",
    "j&k": "Jammu and Kashmir",
    "andaman & nicobar islands": "Andaman and Nicobar Islands",
    "andaman and nicobar islands": "Andaman and Nicobar Islands",
    "dadra & nagar haveli and daman & diu": "Dadra and Nagar Haveli and Daman and Diu",
    "dadra and nagar haveli and daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
    "uttaranchal": "Uttarakhand",
    "uttarakhand": "Uttarakhand",
    "chattisgarh": "Chhattisgarh",
    "chhattisgarh": "Chhattisgarh",
    "tamilnadu": "Tamil Nadu",
    "tamil nadu": "Tamil Nadu",
    "westbengal": "West Bengal",
    "west bengal": "West Bengal",
}

VALID_CATEGORIES = ("SC", "ST", "OBC", "General")


def strip_markdown(text: str) -> str:
    """Remove common markdown markers (**bold**, > quotes, list bullets) for clean display."""
    if not text:
        return ""
    s = _MD_BOLD_RE.sub(lambda m: m.group(1) or m.group(2) or "", text)
    s = _MD_PREFIX_RE.sub(" ", s)
    return _WHITESPACE_RE.sub(" ", s).strip()


def strip_html(text: str | None) -> str:
    """Remove HTML tags, unescape entities, and collapse whitespace."""
    if not text or text.strip().lower() in {"null", "none", "nan"}:
        return ""
    unescaped = html.unescape(text)
    no_scripts = _SCRIPT_STYLE_RE.sub(" ", unescaped)
    cleaned = _HTML_TAG_RE.sub(" ", no_scripts)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def normalize_state(raw_state: str | None) -> str:
    """Normalize Indian state/UT names or return 'unknown'."""
    cleaned = strip_html(raw_state)
    if not cleaned:
        return "unknown"
    key = cleaned.lower().strip()
    if key in STATE_ALIASES:
        return STATE_ALIASES[key]
    return cleaned


def is_valid_url(url: str | None) -> bool:
    """Return True if url is a valid http(s) URL."""
    if not url:
        return False
    u = url.strip()
    return u.startswith("https://") or u.startswith("http://")


def parse_age_bounds(
    raw_min: Any, raw_max: Any, eligibility_text: str = ""
) -> tuple[int | str, int | str]:
    """Parse min_age and max_age conservatively; return 'unknown' when absent."""
    min_age: int | str = "unknown"
    max_age: int | str = "unknown"

    def _to_int(val: Any) -> int | None:
        if val is None or isinstance(val, bool):
            return None
        s = str(val).strip().lower()
        if s in {"", "null", "none", "nan", "inf", "-inf"}:
            return None
        try:
            n = int(float(s))
            return n if 0 <= n <= 120 else None
        except (ValueError, OverflowError):
            return None

    m_min = _to_int(raw_min)
    m_max = _to_int(raw_max)
    if m_min is not None:
        min_age = m_min
    if m_max is not None:
        max_age = m_max

    if min_age == "unknown" and max_age == "unknown" and eligibility_text:
        text = eligibility_text.lower()
        between = re.search(
            r"age\s+(?:between|from)\s+(\d{1,2})\s+(?:to|and|-)\s+(\d{1,2})\s+years?",
            text,
        )
        if between:
            a, b = int(between.group(1)), int(between.group(2))
            if 0 <= a <= b <= 120:
                return a, b
        above = re.search(
            r"(?:minimum\s+age(?:\s+of)?|aged?\s+(\d{1,2})\s+years?\s+(?:and\s+)?above|above\s+the\s+age\s+of)\s*(\d{1,2})?",
            text,
        )
        if above:
            num = above.group(1) or above.group(2)
            if num and 0 <= int(num) <= 120:
                min_age = int(num)

    if isinstance(min_age, int) and isinstance(max_age, int) and min_age > max_age:
        return "unknown", "unknown"

    return min_age, max_age


def parse_gender(raw_gender: str | None, eligibility_text: str = "") -> str:
    """Parse gender constraint: 'female', 'male', 'all', or 'unknown'."""
    g = strip_html(raw_gender).lower()
    if g in {"female", "women", "woman", "girl", "girls"}:
        return "female"
    if g in {"male", "men", "man", "boy", "boys"}:
        return "male"
    t = eligibility_text.lower()
    if re.search(r"\b(only\s+for\s+women|women\s+only|female\s+applicants?\s+only|widows?\s+only)\b", t):
        return "female"
    if g in {"all", "both", "any"}:
        return "all"
    return "unknown"


def parse_category(raw_caste: str | None) -> list[str] | str:
    """Parse social category list (SC/ST/OBC/General) or 'unknown'."""
    if not raw_caste:
        return "unknown"
    s = raw_caste.strip()
    if s in {"", "[]", "null", "None", "nan"}:
        return "unknown"
    items: list[str] = []
    try:
        parsed = json.loads(s)
        if isinstance(parsed, list):
            items = [str(x).strip() for x in parsed]
    except Exception:
        items = [x.strip(" []'\"") for x in re.split(r"[,;/]", s) if x.strip(" []'\"")]

    normed: list[str] = []
    for item in items:
        up = item.upper()
        if up in {"SC", "SCHEDULED CASTE", "SCHEDULED CASTES"}:
            normed.append("SC")
        elif up in {"ST", "SCHEDULED TRIBE", "SCHEDULED TRIBES"}:
            normed.append("ST")
        elif up in {"OBC", "OTHER BACKWARD CLASS", "OTHER BACKWARD CLASSES"}:
            normed.append("OBC")
        elif up in {"GENERAL", "GEN", "UNRESERVED", "UR"}:
            normed.append("General")

    deduped = [c for c in VALID_CATEGORIES if c in set(normed)]
    if not deduped or len(deduped) == len(VALID_CATEGORIES):
        return "unknown"
    return deduped


def parse_income_limit(raw_income: Any, eligibility_text: str = "") -> int | str:
    """Parse annual income limit in INR or return 'unknown'."""
    if raw_income is not None and not isinstance(raw_income, bool):
        s = str(raw_income).strip().lower()
        if s not in {"", "null", "none", "nan", "inf", "-inf"}:
            try:
                val = int(float(s))
                if 1000 <= val <= 100_000_000:
                    return val
            except (ValueError, OverflowError):
                pass

    if eligibility_text:
        t = eligibility_text.lower().replace(",", "")
        m = re.search(
            r"annual\s+(?:family\s+)?income\s+(?:should\s+)?(?:not\s+exceed|below|less\s+than|up\s*to)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*(lakh|lakhs|lac|lacs)?",
            t,
        )
        if m:
            num = float(m.group(1))
            unit = m.group(2)
            if unit:
                num *= 100_000
            val = int(num)
            if 1000 <= val <= 100_000_000:
                return val

    return "unknown"


def parse_occupation(name: str, eligibility_text: str, beneficiary_type: str = "") -> str:
    """Conservatively detect a strict occupation restriction, else 'unknown'."""
    combined = f"{name} {beneficiary_type} {eligibility_text}".lower()
    rules = [
        ("farmer", r"\b(farmer|farmers|kisan|agriculturist|cultivator)s?\b"),
        ("fisher", r"\b(fisherman|fishermen|fisherfolk|fisherwomen)\b"),
        ("student", r"\b(scholarship|student|students|school-going|college\s+student)\b"),
        ("artisan", r"\b(artisan|handicraft|weaver|vishwakarma|craftsperson)s?\b"),
        ("construction_worker", r"\b(construction\s+worker|building\s+and\s+other\s+construction\s+worker|bocw)\b"),
    ]
    matched = [label for label, pat in rules if re.search(pat, combined)]
    if len(matched) == 1:
        return matched[0]
    return "unknown"


def parse_documents(raw_docs: str | None) -> list[str]:
    """Clean documents_required into a concise list of strings, preserving list boundaries."""
    if not raw_docs or raw_docs.strip().lower() in {"null", "none", "nan"}:
        return []
    # Preserve list item boundaries before stripping HTML tags
    with_seps = re.sub(r"(?:<br\s*/?>|</li>|</p>|\n)", " | ", raw_docs, flags=re.IGNORECASE)
    cleaned = strip_markdown(strip_html(with_seps))
    if not cleaned:
        return []
    parts = re.split(r"(?:\s*\|\s*|\s*;\s*|\s+(?=\d+\.\s))", cleaned)
    docs: list[str] = []
    for p in parts:
        p = re.sub(r"^\d+\.\s*", "", p).strip(" .,-")
        if len(p) >= 3:
            docs.append(p)
    return docs[:12]
