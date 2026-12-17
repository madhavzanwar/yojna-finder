# Evaluation Draft

- **Backend:** `param2` (`param2-embedding`)
- **Stand-in active:** `False`
- **Corpus size:** 4688 schemes
- **Not-sure threshold:** 0.58
- **Latency:** p50 = 0.022s, p95 = 0.031s

## Results by Language & Script

| Language / Script | N | Param 2 Hit@1 | Param 2 Hit@5 | BM25 Hit@1 | BM25 Hit@5 |
|-------------------|---|---------------|---------------|------------|------------|
| en (latin) | 30 | 12 (40.0%) | 19 (63.3%) | 15 (50.0%) | 21 (70.0%) |
| hi (devanagari) | 25 | 10 (40.0%) | 13 (52.0%) | 0 (0.0%) | 1 (4.0%) |
| hi-rom (latin) | 5 | 1 (20.0%) | 1 (20.0%) | 1 (20.0%) | 1 (20.0%) |
| mr (devanagari) | 25 | 12 (48.0%) | 18 (72.0%) | 0 (0.0%) | 0 (0.0%) |
| mr-rom (latin) | 5 | 1 (20.0%) | 1 (20.0%) | 2 (40.0%) | 2 (40.0%) |
| **Total** | **90** | **36 (40.0%)** | **52 (57.8%)** | **18 (20.0%)** | **25 (27.8%)** |

## Off-Topic Rejection

- Rejected (`not_sure=True`): **20/20** (100.0%)
- In-scope top-1 cosine range: min=0.5971, median=0.7328, max=0.8129
- Off-topic top-1 cosine range: min=0.3708, median=0.4658, max=0.5615

## Sample Failures (Verbatim)

- `en_01` (en (latin)): "I am a small farmer with 1 hectare of land and need yearly income support" -> expected `['pm-kisan']`, got `['tpfafnfd', 'kalia', 'mds']` (score=0.7187)
- `en_02` (en (latin)): "My crops got damaged due to heavy rain, I need crop insurance" -> expected `['pmfby']`, got `['wbcism', 'cisfnc', 'kuksy']` (score=0.6957)
- `en_03` (en (latin)): "Poor family needing free hospital treatment up to 5 lakh rupees" -> expected `['ab-pmjay']`, got `['dak', 'hmdg', 'kkn-mt']` (score=0.796)
- `en_05` (en (latin)): "Small shopkeeper wanting collateral-free business loan up to 10 lakh" -> expected `['pmmy']`, got `['ssboscbpbs', 'msggvn', 'mfsgbcdc']` (score=0.7472)
- `en_06` (en (latin)): "Traditional carpenter and blacksmith looking for toolkit and low interest loan" -> expected `['pmv']`, got `['tkgthe', 'ltmbocwwb', 'lpwtcw']` (score=0.6508)
- `en_07` (en (latin)): "Unorganised sector worker aged 30 wanting monthly pension after 60" -> expected `['apy']`, got `['pbbwc60y', 'pbcw', 'pm-sym']` (score=0.7366)
- `en_10` (en (latin)): "Accidental death and disability insurance for 20 rupees per year" -> expected `['pmsby']`, got `['aaby', 'iacab', 'gidapge']` (score=0.739)
- `en_12` (en (latin)): "Person with severe disability from BPL family needing monthly pension" -> expected `['igndps']`, got `['dpps', 'matsap', 'disabled-pension']` (score=0.7523)
- `en_15` (en (latin)): "Widow in Uttarakhand needing monthly social security pension" -> expected `['uwps']`, got `['wpup', 'dwp', 'issspwd']` (score=0.7996)
- `en_17` (en (latin)): "Girl child born in Madhya Pradesh needing education and marriage savings" -> expected `['lly']`, got `['gfapphoogcws81s', 'fagcaha18', 'sfg']` (score=0.7409)