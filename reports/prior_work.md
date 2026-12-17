# Prior Work Research — Government Scheme Finders (India)

Date: 2026-12-17

## 1. Existing Projects Surveyed

| # | Project | Stars | Licence | Approach | UI Strengths | Weaknesses |
|---|---------|-------|---------|----------|--------------|------------|
| 1 | [hemant2ai/India-Internships-Hub](https://github.com/hemant2ai/India-Internships-Hub) | 12 | MIT | Static directory + filterable web portal | Clean category badges, live stats header, zero-dependency frontend | Focused on fellowships/internships (~154 items), English-only, keyword filter only |
| 2 | [Yojana-Saathi/Yojana-Saathi](https://github.com/Yojana-Saathi/Yojana-Saathi) | 5 | MIT | Multi-agent LLM + OCR + rule engine | Structured profile intake, document gap checklist | Heavy LLM/OCR stack, complex setup, prone to LLM latency/cost |
| 3 | [Parteek04/myscheme-mern](https://github.com/Parteek04/myscheme-mern) | 3 | None | MERN stack clone of myScheme | Familiar category grid & scheme detail cards | No semantic/multilingual search, requires MongoDB + Node build, no licence |
| 4 | [mayankyadav1711/MyScheme](https://github.com/mayankyadav1711/MyScheme) | 3 | None | Web portal + keyword search | Simple browse-by-category layout | English-only keyword matching, small static dataset, no licence |
| 5 | [Nyxiflare/scheme-finder](https://github.com/Nyxiflare/scheme-finder) | 2 | MIT | Agent skill (LLM + web browsing) | Natural-language multilingual examples, tri-state eligibility | Requires an LLM coding agent + live web browsing; not a standalone citizen web app |
| 6 | [tchxm/YojanaSaarthi](https://github.com/tchxm/YojanaSaarthi) | 2 | MIT | Deterministic rule engine (no LLM) | Traceable "why you qualify" rule explanation | Only 26 schemes, requires exact structured form input, no free-text search |
| 7 | [fritzhand/startup-india-guide](https://github.com/fritzhand/startup-india-guide) | 2 | MIT | Docs site with stage/sector filters | Verbatim eligibility + official source links, state map | Startups only (69 schemes), English-only |
| 8 | [ananyaseeta/Eligibility-First-Community-Access-Platform](https://github.com/ananyaseeta/Eligibility-First-Community-Access-Platform) | 2 | None | Amazon Nova AI + profile forms | Multilingual UI (EN/HI/TA), eligibility-first cards | Uses proprietary LLM for matching, requires user login, no licence |
| 9 | [Devanshujain336/HealthMitra__HealthAssistingchatbot_using_N8N](https://github.com/Devanshujain336/HealthMitra__HealthAssistingchatbot_using_N8N) | 2 | None | n8n workflow + Gemini LLM chatbot | WhatsApp-first low-bandwidth UX | Health-only, LLM chatbot (hallucination risk), no licence |

## 2. UI/UX Ideas Borrowed (Ideas Only — Original Implementation)

No source code is copied from any of the repositories above. We adopt the following **design ideas**:
1. **Single-screen citizen intake ("Ask")** inspired by `Nyxiflare/scheme-finder` and `Yojana-Saathi`: one large, friendly text box where a person describes their life in their own words, paired with clickable example queries in Marathi, Hindi, and English.
2. **Optional hard-fact chips** (State, Age, Gender, Category, Income, Occupation) inspired by `Eligibility-First-Community-Access-Platform`: optional, never mandatory, and `"unknown"` never excludes a scheme.
3. **Explainable result cards** inspired by `tchxm/YojanaSaarthi` and `fritzhand/startup-india-guide`:
   - Scheme name + state/ministry badge
   - One-line benefit summary
   - "Why it matched" (semantic score + matching hard facts)
   - Verbatim eligibility & documents needed (collapsible/cleanly laid out)
   - Prominent "Apply on official site" link + "Information may be outdated — confirm at the official site" notice.
4. **Honest fallback**: Unlike LLM chatbots that guess when unsure, we show a clear **"Not sure — ask at your nearest CSC / Gram Panchayat office"** card below a calibrated similarity threshold.

## 3. What Makes Yojana Finder Different

- **Multilingual meaning search with Param 2 Embedding only**: Bridges formal English scheme rules and everyday Marathi, Hindi, English, or romanised queries without any LLM, translation API, or re-ranker.
- **Zero LLM hallucination**: Every word on a result card comes directly from cleaned public scheme records.
- **Transparent comparison**: Side-by-side "Matched by meaning (Param 2)" vs "Matched by words (BM25)" tab so judges and citizens can see why semantic embeddings beat keyword search on cross-lingual and colloquial queries.
- **Honest "Not sure"**: Calibrated cosine-similarity cutoff rejects out-of-scope queries instead of fabricating answers.
