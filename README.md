# AVINYA — Voice-First Permanent Member for Indian Universities

> **Sarvam Year-End Hackathon (Dec 25 – 30, 2026) · Team Avinya**  
> **Admin feeds Ordinances, Scanned Circulars & Graduating Senior Handovers once → Students & Parents simply TALK in 10 Indian languages.**

![Avinya Two-Portal Voice Architecture](docs/architecture-wireframe.png)

---

## Why Avinya?
Every year at Indian universities, colleges, and student clubs:
1. **Institutional amnesia:** Graduating seniors leave with years of project lessons, lab warnings, and campus know-how.
2. **Dense, amended PDFs:** Students and non-English-speaking parents struggle to navigate 200-page Academic Ordinances, NEP 2020 credit rules, and scanned ATKT/attendance circulars where new amendments override old clauses.

**Avinya solves this with a clean Two-Portal Architecture:**
- **Part 1 — `AVINYA FEEDER` (`/admin`, Admin Studio):** Registrars, Deans, Faculty, and Club Leads drop scanned PDFs/circulars (**Sarvam Document AI OCR**) or record graduating senior voice handovers (**Saaras v4 STT**) → auto-extracts an amendment-aware **Knowledge Graph** (**LightRAG-inspired NetworkX + Sarvam 105B + EmbeddingGemma 2**) → 1-click **Publish**.
- **Part 2 — `AVINYA SAATHI` (`/`, Common User Portal):** A zero-clutter, **UX4G-accessible** (`A- / A / A+`, High Contrast, WCAG AA) voice portal for students and parents. **Talk, don't fill forms** in 10 Indian languages + English → hear a natural, expressive spoken reply (**Bulbul v4 Flash / Sarvam's latest TTS model**) paired with a calibrated **Sarvam Prism** Eligibility Verdict and a cited step-by-step action checklist.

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

### 3. Run the Two-Portal Server
```bash
uvicorn app.main:app --reload --port 8000
```
- **Student & Parent Voice Portal (`Avinya Saathi`):** http://localhost:8000/
- **Admin Studio (`Avinya Feeder`):** http://localhost:8000/admin
- **Interactive OpenAPI Docs:** http://localhost:8000/docs

*(Works even before adding `SARVAM_API_KEY` in a grounded local preview mode using the seeded Indian University Knowledge Graph; add your key in `.env` to activate live Sarvam API calls across all 7 products.)*

---

## Behind-the-Scenes Evaluation & Anti-Hallucination Loop
Evals are kept **off the user-facing UI** and run as our engineering optimization harness (`evals/run_evals.py`) to systematically tune OCR chunking, graph traversal depth, and **Sarvam Prism** hallucination guards:

```bash
python3 -m evals.run_evals
pytest -v
```

Benchmarking **Avinya Amendment-Aware GraphRAG** vs. **Naive Vector RAG** on `evals/golden_dataset.json` tests:
- Multi-hop amendment overrides (*Exam Circular #19 amending Ordinance §6.4 ATKT cap from 3 → 4*)
- Strict numeric boundary traps (*<65% attendance strictly detained under §3.1*)
- Combined official policy + graduating senior voice handover tips (*Exam Cell Window #2, F405 smoke stopper*)
- Out-of-scope abstention (*refuses to hallucinate unknown rules via `NEEDS_OFFICIAL_CHECK`*)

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
- **Day 1 (Dec 25):** Two-Portal architecture (`Avinya Feeder` + `Avinya Saathi`), all 7 Sarvam API wrappers, amendment-aware Knowledge Graph, seeded Indian University NEP/ATKT/Senior Handover corpus, UX4G-accessible UI, and behind-the-scenes Eval harness.
- **Days 2–4 (Dec 26–29):** Live real-university PDF ingestion benchmark with Sarvam Document AI, streaming voice latency optimization, expressive TTS stress-testing + feedback report, live deployment, and demo video.
