# Dataset Selection Report

Date: 2026-12-17

## 1. Candidate Datasets Evaluated

| Candidate | Source | Size | Fields | Languages | Last Updated | Licence / Terms |
|-----------|--------|------|--------|-----------|--------------|-----------------|
| `smartduketech/indian-government-schemes-2025` | Hugging Face (`Schemes.csv`) | **4,693 schemes** (central + all states/UTs) | `slug`, `name`, `description`, `ministry`, `department`, `state`, `category`, `beneficiary_type`, `benefits`, `eligibility_text`, `application_process`, `documents_required`, `apply_url`, `official_url`, + pre-extracted eligibility columns | English (scheme text; metadata tags `en/hi/ta/te`) | 2026-07-06 | **CC-BY-4.0** (dataset card); underlying scheme texts sourced from `myscheme.gov.in` |
| `shrijayan/gov_myscheme` | Hugging Face | ~400+ PDFs in `text_data/` (with duplicate `copy.pdf` files) | Unstructured PDFs | English | 2025-02-09 | Apache-2.0 |
| `myscheme.gov.in` (live portal) | National e-Governance Division (NeGD) | ~4,000+ schemes | Full scheme pages | EN / HI / regional | Live | Government of India portal; scraping live pages risks rate limits / ToS ambiguity |
| `data.gov.in` | Open Government Data Platform India | Fragmented ministry CSVs | Varies widely by ministry; often lacks unified eligibility/documents/apply URL | EN | Varies | Government Open Data License – India (GODL) |

## 2. Decision

We selected **`smartduketech/indian-government-schemes-2025`** (`Schemes.csv`, downloaded to `data/raw/Schemes.csv`, gitignored) as our primary corpus.

### Why
1. **Scale & Coverage**: 4,693 central and state schemes — well above the 1,000+ target, covering every major state and central ministry.
2. **Rich Structured + Unstructured Fields**: Contains `name`, `ministry`, `state`, `description`, `benefits`, `eligibility_text`, `documents_required`, `official_url`, `apply_url`, and `category` — everything needed for Param 2 embedding, BM25 search, and citizen result cards.
3. **Clear Dataset Licence**: Published on Hugging Face under **CC-BY-4.0**, with `official_url` pointing back to `myscheme.gov.in/schemes/<slug>` and `apply_url` pointing to official ministry/state portals.

### Risks & Mitigations
- **Source Terms & Freshness**: Because `Schemes.csv` is a snapshot of `myscheme.gov.in` (scraped July 2026), scheme rules or URLs may have changed since scraping, and `myscheme.gov.in` itself is a Government of India portal.
  - **Mitigation**: Every result card displays *"Information may be outdated — confirm at the official site"* and links directly to `official_url` / `apply_url`. We also record this risk in `README.md` and `NOTES.md`.
- **Pre-parsed Eligibility Columns**: The raw CSV includes `eligibility_*` columns from the scraper; in Phase 2 (`scripts/clean_data.py`), we validate and re-parse hard-rule fields conservatively from `eligibility_text` and raw columns, defaulting to `"unknown"` whenever not clearly stated so we never invent eligibility or wrongly exclude a citizen.
