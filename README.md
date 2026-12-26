# AVINYA — One Sovereign Voice Pipeline for Every Indian Campus & Club

> **Sarvam Year-End Hackathon (Dec 25 – 30, 2026) · Team Avinya · Track: `Beta Testers`**  
> **Admin feeds PDFs, Web Portals & Graduating Senior Handovers once → Students, Parents & Club Members simply TALK in 10 Indian languages.**

![Avinya Two-Portal Voice Architecture](docs/architecture-wireframe.png)

---

## Why Avinya?
Every year across Indian universities, colleges, and student technical clubs:
1. **Institutional amnesia:** Graduating seniors leave with years of project lessons, lab warnings, and campus know-how.
2. **Dense, amended PDFs:** Students and non-English-speaking parents struggle to navigate 100+ page Academic Ordinances, NEP 2020 credit rules, and scanned ATKT/attendance circulars where new amendments override old clauses.

**Avinya solves this with One Self-Improving Pipeline (9 Sarvam Products + 3 Bounded RSI Loops) → 3 Flagship Products (+ more):**
- **Showcase Hub (`/hub`):** Proves **one full-proof pipeline** spawns **3 completely different real-world products** with strict tenant isolation:
  1. **Product 1 — Avinya Chat Bot: Vihang Drone Club (SSGMCE Shegaon)** (`/?workspace=vihang_club`, [`ssgmce.ac.in/vihang/#/`](https://www.ssgmce.ac.in/vihang/#/)) + Shared **DGCA & Drone Federation**
  2. **Product 2 — University Chat Bot: IIT Madras (B.Tech 2024)** (`/?workspace=iit_madras`) + Shared **UGC (NEP 2020)** *(plus SSGMCE Shegaon SGBAU)*
  3. **Product 3 — Nyaya Saathi: Legal & Advocates Portal** (`/?workspace=legal_advocate`) + Shared **BNS / BNSS / BSA 2023 & CPC Order VII**
  *(Plus Campus Robotics Club + IEEE RAS, and Campus Motorsports Club + SAE/MoRTH!)*
- **3 Bounded Recursive Self-Improvement (RSI) Loops (`avinya/rsi.py`):**
  - **Loop 1 — Inference-Time `Sarvam Prism` Reflexion:** Automatically widens isolated retrieval and repairs borderline answers (`grounding < 0.85`), accepting ONLY strictly higher Prism scores.
  - **Loop 2 — Closed-Loop `TTS → Saaras v4` Acoustic Pronunciation RSI:** Feeds synthesized audio back into `Saaras v4` — boosted University Roman-numeral acoustic accuracy **`65% → 94% (+29%)`** (fixing `"VIII"` → `"AIE"` to `"eighth"`) and Legal `§318`/`§63` **`+9%`**.
  - **Loop 3 — Knowledge-Gap Self-Healing Queue (`/admin`):** Logs unanswered `NEEDS_OFFICIAL_CHECK` blind spots per workspace and auto-verifies them (`OPEN → SELF_HEALED`) once admins feed the missing rule.
- **Part 1 — `AVINYA FEEDER` (`/admin`, Admin Studio):** Registrars, Deans, Faculty, and Club Leads create isolated workspaces, link shared regulatory bodies, drop scanned PDFs/circulars (**Sarvam Document AI OCR**), 1-click scrape public university pages (**ethical Portal Web Scraper** respecting `robots.txt`), or record graduating senior voice handovers (**Saaras v4 STT**) into an amendment-aware **Knowledge Graph** (**Sarvam 105B + EmbeddingGemma 2**).
- **Part 2 — `AVINYA SAATHI` (`/?workspace=<id>`, Common User Portal):** A zero-clutter, **UX4G-accessible** (`A- / A / A+`, High Contrast, WCAG AA) voice portal for students, parents, and club members. **Talk, don't fill forms** in 10 Indian languages + English → hear natural expressive speech (**Bulbul v4 Flash / Sarvam's latest TTS model** with our Roman-numeral pre-TTS normalizer) paired with a calibrated **Sarvam Prism** Eligibility Verdict and a cited step-by-step action checklist.

---

## 100% Sarvam AI Stack (7 Integrated Products)

| # | Sarvam Product | Exact API / Model Used | Role in Avinya |
| :- | :--- | :--- | :--- |
| 1 | **Document AI** | `/doc-ai/v1` Parse (`client.doc_ai.parse`) | OCRs messy scanned bilingual Academic Ordinances, NEP circulars, and lab SOPs into structured Markdown + tables. |
| 2 | **Sarvam 105B** | `sarvam-105b` & `sarvam-105b-conversations` (`/v2/chat/completions`) | Extracts typed Knowledge Graph entities/amendment edges (`AMENDS`, `GOVERNS`, `REQUIRES`, `WARNS`) and synthesizes grounded, cited answers. |
| 3 | **Token Factory** | `embeddinggemma-2` (`/v2/embeddings`) | Powers dual-level semantic retrieval for Knowledge Graph seed matching with required task prefixes. |
| 4 | **Sarvam Prism** | `sarvam-prism` (`/v2/systemone` Decisions API) | Computes calibrated Policy Verdicts (`ELIGIBLE` / `CONDITIONAL` / `NOT_ELIGIBLE` / `NEEDS_OFFICIAL_CHECK`) + real-time anti-hallucination grounding verification + behind-the-scenes eval judging. |
| 5 | **Saaras** | `saaras:v4` (`/speech-to-text`) | Transcribes student/parent voice queries and graduating senior voice handovers with campus domain `keyterms` prompting (`ATKT`, `NEP 2020`, `Condonation`, `CGPA`, `F405`). |
| 6 | **Bulbul / Latest TTS** | `bulbul:v4-flash` & configurable Sarvam's latest expressive TTS model via `.env` | Speaks warm, expressive multilingual answers & warnings (auto-chunked to ≤480 chars per request). |
| 7 | **Mayura / Sarvam Translate** | `mayura:v1` (`/translate`) | Translates queries, verdicts, and checklists across **10 Indian languages + English**. |

---

## Supported Indian Languages (10 Indian Languages + English)
| Language | Native Script | BCP-47 Code |
| :--- | :--- | :--- |
| Hindi | हिंदी | `hi-IN` |
| Marathi | मराठी | `mr-IN` |
| Tamil | தமிழ் | `ta-IN` |
| Telugu | తెలుగు | `te-IN` |
| Bengali | বাংলা | `bn-IN` |
| Gujarati | ગુજરાતી | `gu-IN` |
| Kannada | ಕನ್ನಡ | `kn-IN` |
| Malayalam | മലയാളം | `ml-IN` |
| Punjabi | ਪੰਜਾਬੀ | `pa-IN` |
| Odia | ଓଡ଼ିଆ | `od-IN` |
| English (India) | English | `en-IN` |

---

## Quickstart

### 1. Clone & Install
```bash
git clone https://github.com/pratik-mk25/avinya-saathi.git
cd avinya-saathi
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Your Sarvam API Key
Get an API key from [Indus Key Management](https://indus.sarvam.ai/key-management):
```bash
cp .env.example .env
# Edit .env and set SARVAM_API_KEY=<your-key>
# Optional (Beta Testers): set SARVAM_EXPRESSIVE_TTS_MODEL in .env to enable Sarvam's latest expressive TTS model
```

### 3. Run the Multi-Portal Server
```bash
uvicorn app.main:app --reload --port 8055
```
- **Pipeline Showcase Hub (5 Live Isolated Portals):** http://localhost:8055/hub
- **Student & Parent Voice Portal (`Avinya Saathi`):** http://localhost:8055/?workspace=ssgmce_shegaon (or `iit_madras`, `vihang_club`, `robotics_club`, `motorsports_club`)
- **Admin Studio (`Avinya Feeder`):** http://localhost:8055/admin
- **Interactive OpenAPI Docs:** http://localhost:8055/docs

*(Works even before adding `SARVAM_API_KEY` in a grounded local preview mode using the pre-built 354-node Knowledge Graph; add your key in `.env` to activate live Sarvam API calls across all 7 products.)*

---

## Live Sarvam Benchmarks & Beta Testers Engineering Highlights
Evals stay **off the user-facing UI** and run behind the scenes (`evals/run_live_evals.py` & `evals/stress_test_beta_tts.py`) to systematically optimize our 7-product Sarvam pipeline:

| Benchmark Metric | Result | Notes |
| :--- | :--- | :--- |
| **Real Official Pages OCR'd** | **127 pages (559,280 chars)** | UGC NEP 2020 (32p), IIT Madras B.Tech Ordinance 2024 (21p), SGBAU/SSGMCE Marathi+English B.E. Gazettes (74p) via **Document AI Parse** in ~32s |
| **Knowledge Graph Scale** | **358 nodes · 213 edges · 256 docs** | Strictly tenant-isolated across 6 workspaces (3 flagship: Club · University · Legal) + 5 shared regulatory bodies |
| **Avinya v2 Hybrid GraphRAG vs Naive RAG** | **+25.0 pp Recall Gain** | `100%` recall on all 7/7 answerable real-corpus questions (*UGC Exit Credits: 1.00 vs 0.00*, *IITM Honours: 1.00 vs 0.25*) |
| **Sarvam Prism Grounding Faithfulness** | **97.3% Faithfulness (2.7% risk)** | Real-time calibrated multi-question verification (`choice` + `noul`) with strict out-of-scope abstention |
| **Sarvam 105B Extraction Speedup** | **11× faster (`9.2s → 0.83s`)** | Solved `reasoning_tokens` saturation on JSON extraction via `reasoning_effort="none"` + `response_format="json_object"` |
| **Roman-Numeral Pre-TTS Speech Normalizer** | **`Sem IV` → `"Semester fourth"`** | Fixes raw TTS letter-spelling (`"V-I-I"` → `"seventh"`) in Indian ordinances without corrupting acronyms (`IITM`, `ATKT`, `5V`) |
| **6-Language Expressive TTS Stress Harness** | **1,794 ms avg (0 warnings 5/6 langs)** | Tested EN/MR/HI/TA/TE/BN vs. `bulbul:v4-flash` (1,384 ms) and documented real feedback for Sarvam's product team |

```bash
python3 -m evals.run_evals
python3 -m evals.run_live_evals
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=. pytest -v
```

---

## Project Structure
```text
avinya-saathi/
├── avinya/
│   ├── config.py                    # 11-language catalog, keyterms, env settings
│   ├── pipeline.py                  # Admin Feeder + Student Saathi orchestration
│   ├── sarvam/                      # 7 dedicated Sarvam AI product integrations
│   │   ├── document_ai.py           # Document AI Parse OCR (/doc-ai/v1)
│   │   ├── llm.py                   # Sarvam 105B & Conversations (/v2/chat/completions)
│   │   ├── embeddings.py            # Token Factory EmbeddingGemma 2 (/v2/embeddings)
│   │   ├── prism.py                 # Sarvam Prism Decisions API (/v2/systemone)
│   │   ├── stt.py                   # Saaras v4 STT with keyterms (/speech-to-text)
│   │   ├── tts.py                   # Bulbul v4 Flash + configurable expressive TTS
│   │   └── translate.py             # Mayura v1 Translate across 10 Indian languages
│   ├── graph/knowledge_graph.py     # Amendment-aware NetworkX + EmbeddingGemma 2 GraphRAG
│   └── data/seed_university_corpus.py
├── app/
│   ├── main.py                      # FastAPI Two-Portal API & server
│   ├── templates/saathi.html        # Part 2: Student & Parent UX4G Voice Portal
│   ├── templates/feeder.html        # Part 1: Admin OCR & Knowledge Graph Studio
│   └── static/styles.css            # UX4G + Sarvam Indigo/Saffron design system
├── evals/                           # Behind-the-scenes Eval & Optimization Harness
└── tests/                           # Pytest regression suite
```

## Build Sprint Log
- **Day 1 (Dec 25):** Two-Portal architecture (`Avinya Feeder` + `Avinya Saathi`), all 7 Sarvam API wrappers, amendment-aware Knowledge Graph, UX4G-accessible UI, and behind-the-scenes Eval harness.
- **Day 2 (Dec 26):** Full 127-page real official PDF OCR corpus (UGC + IIT Madras + SSGMCE/SGBAU), Avinya v2 Hybrid GraphRAG (`97.3%` Sarvam Prism Faithfulness, `+25.0 pp` recall), **1-Pipeline Showcase Hub (`/hub`)**, 5 strictly isolated composable workspaces including **Vihang Club (SSGMCE Shegaon, `ssgmce.ac.in/vihang/#/`)**, ethical 1-click Portal Web Scraper, **Roman-Numeral Pre-TTS Speech Normalizer**, 6-language expressive TTS benchmark, and 11/11 passing tests.
- **Days 3–5 (Dec 27–29):** Public live deployment (+10 pts), 2-minute demo video (+10 pts) with live Before/After Roman-numeral audio showcase, and final submission.
