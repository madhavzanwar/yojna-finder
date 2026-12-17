# Scheme Text Representation Experiment

## Decision Rule (Pre-registered)
- Compare 3 text representations on a 500-scheme sample (all eval targets + random schemes) against `eval/questions.jsonl` (90 queries).
- Winner must lead by >= 3 `hit@5`; otherwise choose `C_name_benefits_elig`.

## Results

| Representation | Hit@1 | Hit@5 | Total |
|----------------|-------|-------|-------|
| `A_name_desc` | 43 (47.8%) | 58 (64.4%) | 90 |
| `B_name_desc_elig` | 52 (57.8%) | 69 (76.7%) | 90 |
| `C_name_benefits_elig` | 54 (60.0%) | 75 (83.3%) | 90 |

**Selected representation:** `C_name_benefits_elig`
