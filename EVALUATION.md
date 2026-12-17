# Evaluation Report — Yojana Finder

## 1. What Was Tested (Facts)

- **Corpus:** 4,688 cleaned central and state schemes (`data/schemes.jsonl`) embedded with BharatGen `param2-embedding` (2048-dim float16 vectors, `C_name_benefits_elig` representation).
- **In-scope test set:** 90 realistic citizen queries (`eval/questions.jsonl`) across 5 language/script buckets:
  - English (Latin): 30
  - Hindi (Devanagari): 25
  - Hindi (Romanised): 5
  - Marathi (Devanagari): 25
  - Marathi (Romanised): 5
- **Off-topic test set:** 20 out-of-scope queries (`eval/offtopic.jsonl`) covering cricket scores, train schedules, recipes, weather, and gibberish in English, Hindi, and Marathi.
- **Baselines compared:** Param 2 cosine similarity (numpy) vs. BM25 word search (`rank_bm25.BM25Okapi`) over the same 4,688 schemes.

## 2. How "Right" Is Decided

- Each query in `eval/questions.jsonl` has 1–2 hand-verified `expected_ids` from `data/schemes.jsonl` (`myscheme.gov.in` slugs).
- **Hit@1:** Top-1 returned scheme ID is in `expected_ids`.
- **Hit@5:** At least one of the top-5 returned scheme IDs is in `expected_ids`.
- **Off-topic rejection:** `not_sure == True` when top-1 cosine score < `not_sure_threshold` (`0.58` in `config.json`).

## 3. Results (Measured)

- **Latency (with prepared query cache / numpy cosine):** p50 = `0.023s`, p95 = `0.033s`. (Live uncached Param 2 API call latency observed during corpus/cache embedding: ~1.4s per request.)
- **Off-topic rejection rate:** **20/20 (100.0%)** rejected at `not_sure_threshold = 0.58`.
  - In-scope top-1 cosine range: `min = 0.5971`, `median = 0.7328`, `max = 0.8129`
  - Off-topic top-1 cosine range: `min = 0.3708`, `median = 0.4658`, `max = 0.5615`

| Language / Script | N | Param 2 Hit@1 | Param 2 Hit@5 | BM25 Hit@1 | BM25 Hit@5 |
|---|---:|---:|---:|---:|---:|
| English (`latin`) | 30 | 12 (40.0%) | 19 (63.3%) | 15 (50.0%) | 21 (70.0%) |
| Hindi (`devanagari`) | 25 | 10 (40.0%) | 13 (52.0%) | 0 (0.0%) | 1 (4.0%) |
| Hindi (`romanised`) | 5 | 1 (20.0%) | 1 (20.0%) | 1 (20.0%) | 1 (20.0%) |
| Marathi (`devanagari`) | 25 | 12 (48.0%) | 18 (72.0%) | 0 (0.0%) | 0 (0.0%) |
| Marathi (`romanised`) | 5 | 1 (20.0%) | 1 (20.0%) | 2 (40.0%) | 2 (40.0%) |
| **Total** | **90** | **36 (40.0%)** | **52 (57.8%)** | **18 (20.0%)** | **25 (27.8%)** |

## 4. Sample Failures (Verbatim)

- `en_01` (en): `"I am a small farmer with 1 hectare of land and need yearly income support"` -> expected `['pm-kisan']`, got `['tpfafnfd', 'kalia', 'mds']` (score=0.7187)
- `en_02` (en): `"My crops got damaged due to heavy rain, I need crop insurance"` -> expected `['pmfby']`, got `['wbcism', 'cisfnc', 'kuksy']` (score=0.6957)
- `en_03` (en): `"Poor family needing free hospital treatment up to 5 lakh rupees"` -> expected `['ab-pmjay']`, got `['dak', 'hmdg', 'kkn-mt']` (score=0.796)
- `en_05` (en): `"Small shopkeeper wanting collateral-free business loan up to 10 lakh"` -> expected `['pmmy']`, got `['ssboscbpbs', 'msggvn', 'mfsgbcdc']` (score=0.7472)
- `en_07` (en): `"Unorganised sector worker aged 30 wanting monthly pension after 60"` -> expected `['apy']`, got `['pbbwc60y', 'pbcw', 'pm-sym']` (score=0.7366)

## 5. Analysis & Limitations (Interpretation / Opinion)

- **Why Param 2 beats BM25 overall (57.8% vs 27.8%):** Scheme descriptions are written in English, so BM25 gets 0–4% on Devanagari Hindi and Marathi queries, whereas Param 2 achieves 52% Hit@5 on Hindi and 72% Hit@5 on Marathi without any translation API.
- **Why some "failures" are actually relevant:** Without state filters, state-specific equivalents (e.g., Odisha's `kalia` for farmer income support, or `pm-sym` for unorganised worker pension) rank alongside the single central scheme ID listed in `expected_ids`.
- **Weakness on romanised queries:** Romanised Hindi/Marathi (`hi-rom`, `mr-rom`) scored 20% Hit@5 (1/5 each), showing that Devanagari or English queries perform much better.
- **Methodological limits:** Small sample (90 in-scope, 20 off-topic), questions written by the team, and the same 90+20 set was used to calibrate `not_sure_threshold` (`0.58`) and report metrics.
