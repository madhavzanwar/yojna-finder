# Project Notes & Risks

- **Dataset Provenance & Freshness:** `data/schemes.jsonl` (4,688 schemes) is cleaned from `smartduketech/indian-government-schemes-2025` (CC-BY-4.0), which itself is a July 2026 snapshot of `myscheme.gov.in`. Because scheme rules, budgets, and application URLs can change on official portals, the UI displays *"Information may be outdated — confirm at the official site"* on every card and links directly to `apply_url` / `official_url`.
- **Eligibility Parsing:** Hard-rule fields (`min_age`, `max_age`, `gender`, `category`, `income_limit`, `occupation`) are parsed conservatively from structured columns and explicit eligibility text, defaulting to `"unknown"` whenever not clearly stated so citizens are never wrongly excluded.
