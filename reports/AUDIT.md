# Deep Audit Report — Yojana Finder

Date: 2026-12-17

| # | Check | Status | Evidence |
|---|-------|--------|----------|
| 1 | Param 2 Embedding is the ONLY AI model (no LLM, TTS, STT, translation, langdetect, re-ranker) | **PASS** | `python scripts/check_submission.py` -> `ALL SUBMISSION CHECKS PASSED!` |
| 2 | Every Param 2 call routed through `app/param2.py` and logged to `logs/model_calls.jsonl` without API key | **PASS** | `python scripts/gen_readme_calls.py` -> 268 total calls (`cache`: 31, `corpus`: 147, `eval`: 49, `query`: 41), 100% `param2`; `test_param2_api_request_format_and_retry` verifies key never logged |
| 3 | Secrets & logs gitignored; no key-like strings committed | **PASS** | `.gitignore` ignores `.env` and `logs/`; `scripts/check_submission.py` scanned all `git ls-files` -> 0 matches |
| 4 | Real Param 2 vectors match cleaned corpus count (4,688) and `SUBMISSION_MODE=1` refuses stand-in | **PASS** | `data/vectors_meta.json`: `backend="param2"`, `count=4688`, `dim=2048`; `test_standin_refused_in_submission_mode` PASSED |
| 5 | Offline unit test suite (outbound network blocked in `tests/conftest.py`) | **PASS** | `pytest -v` -> `15 passed in 1.84s` |
| 6 | End-to-end Playwright browser QA (EN/HI/MR searches, Not-sure screen, keyboard nav, mobile 360x740, 0 console/page errors) | **PASS** | `python scripts/browser_qa.py` -> `PLAYWRIGHT QA PASSED: all 3 languages, not-sure, keyboard, mobile 360x740, 0 console/page errors!` Screenshots in `reports/screens/` |
| 7 | Diagrams rendered at 2x with `rough.js` + `Virgil` (OFL-1.1) and embedded in `README.md` | **PASS** | `docs/architecture.png`, `docs/workflow.png`, `docs/diagram/OFL.txt` present and linked in `README.md` |
| 8 | Startup time, edge cases (empty, 1,000-char, emoji, mixed-script), and API-down BM25 fallback | **PASS** | Startup `0.881s` (`4688` records, `Standin: False`); `empty` -> `not_sure=True`; `long_1000` -> `0.6407` (5 results); `emoji` -> `0.6955` (5 results); `mixed_script` -> `0.7652` (5 results) |
| 9 | Honest evaluation metrics backed by `EVALUATION.md` and `reports/EVALUATION_DRAFT.md` | **PASS** | `python scripts/evaluate.py` -> `Param2 hit@5=52/90, BM25 hit@5=25/90, off-topic rejected=20/20` |
| 10 | Licences & dataset risks documented | **PASS** | `README.md`, `NOTES.md`, `reports/prior_work.md`, `reports/data_choice.md` credit CC-BY-4.0 dataset, Apache-2.0/MIT/BSD-3-Clause/OFL-1.1 dependencies, and note July 2026 snapshot freshness risk |
| 11 | Multi-subagent deep audit (Backend + Frontend P0/P1/P2 fixes) | **PASS** | Fixed URL protocol validation, Markdown stripping, thread-safe locks & bounded rate-limiter, full EN/HI/MR i18n, 429/500/network error cards, WCAG AA contrast, 360px tab wrapping, and `ArrowLeft`/`ArrowRight` tab navigation |
